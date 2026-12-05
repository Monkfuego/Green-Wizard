"""Main Trading Engine — orchestrates data, strategies, risk, and execution."""
import asyncio
import time
from typing import Dict, List
from datetime import datetime

import ccxt.async_support as ccxt

from core.portfolio import Portfolio
from core.risk_manager import RiskManager
from core.data_feed import DataFeed
from strategies import build_strategy
from utils.logger import get_logger

log = get_logger(__name__)


class TradingEngine:
    def __init__(self, config: dict):
        self.config = config
        self.mode = config["mode"]
        self.symbols = config["trading"]["symbols"]
        self.timeframe = config["trading"]["timeframe"]

        # Exchange
        ex_cfg = config["exchange"]
        exchange_class = getattr(ccxt, ex_cfg["name"])
        self.exchange = exchange_class({
            "apiKey": ex_cfg.get("api_key"),
            "secret": ex_cfg.get("api_secret"),
            "sandbox": ex_cfg.get("sandbox", True),
            "enableRateLimit": True,
        })

        # Core components
        self.portfolio = Portfolio(config["trading"]["initial_capital"],
                                   config["trading"]["quote_currency"])
        self.risk = RiskManager(config["risk"], self.portfolio)
        self.data_feed = DataFeed(self.exchange, self.symbols, self.timeframe)

        # Strategies per symbol
        self.strategies = {}
        for sym in self.symbols:
            self.strategies[sym] = [
                build_strategy(s["name"], s.get("params", {}))
                for s in config["strategies"]["active"]
            ]

        self._running = False

    async def start(self):
        log.info(f"🚀 Starting engine in {self.mode.upper()} mode")
        log.info(f"Symbols: {self.symbols} | Timeframe: {self.timeframe}")
        await self.exchange.load_markets()
        self._running = True
        asyncio.create_task(self._heartbeat_loop())

    async def stop(self):
        log.info("🛑 Stopping engine...")
        self._running = False
        await self.exchange.close()

    async def _heartbeat_loop(self):
        """Main loop: fetch data → run strategies → execute signals."""
        while self._running:
            try:
                for symbol in self.symbols:
                    df = await self.data_feed.get_candles(symbol)
                    if df is None or len(df) < 50:
                        continue
                    await self._process_symbol(symbol, df)
                await asyncio.sleep(self._loop_interval())
            except Exception as e:
                log.exception(f"Engine loop error: {e}")
                await asyncio.sleep(5)

    def _loop_interval(self) -> float:
        tf_seconds = {"1m": 60, "5m": 300, "15m": 900,
                      "1h": 3600, "4h": 14400, "1d": 86400}
        return max(10, tf_seconds.get(self.timeframe, 60) / 4)

    async def _process_symbol(self, symbol: str, df):
        signals = []
        for strat in self.strategies[symbol]:
            sig = strat.on_candles(symbol, df)
            if sig:
                signals.append((strat, sig))

        if not signals:
            return

        # Consensus: majority vote across strategies
        long_votes = sum(1 for _, s in signals if s.side == "long")
        short_votes = sum(1 for _, s in signals if s.side == "short")
        total = len(signals)

        if long_votes > total / 2 and not self.portfolio.has_position(symbol):
            if self.risk.can_open(symbol, "long"):
                await self._execute_entry(symbol, "long", signals)
        elif short_votes > total / 2 and not self.portfolio.has_position(symbol):
            if self.risk.can_open(symbol, "short"):
                await self._execute_entry(symbol, "short", signals)

        # Check exits
        if self.portfolio.has_position(symbol):
            await self._check_exits(symbol, df)

    async def _execute_entry(self, symbol, side, signals):
        price = float(signals[0][1].price)
        size = self.risk.position_size(symbol, price)
        if size <= 0:
            return

        if self.mode == "paper":
            log.info(f"[PAPER] {side.upper()} {size} {symbol} @ {price}")
            self.portfolio.open_position(symbol, side, size, price)
        else:
            try:
                order_side = "buy" if side == "long" else "sell"
                order = await self.exchange.create_market_order(
                    symbol, order_side, size
                )
                log.info(f"[LIVE] {order}")
                self.portfolio.open_position(
                    symbol, side, size, float(order["average"])
                )
            except Exception as e:
                log.exception(f"Order failed: {e}")

    async def _check_exits(self, symbol, df):
        pos = self.portfolio.positions[symbol]
        current_price = float(df.iloc[-1]["close"])
        pnl_pct = pos.pnl_pct(current_price)

        sl = self.config["risk"]["stop_loss_pct"]
        tp = self.config["risk"]["take_profit_pct"]

        exit_reason = None
        if pnl_pct <= -sl:
            exit_reason = "stop_loss"
        elif pnl_pct >= tp:
            exit_reason = "take_profit"

        if exit_reason:
            await self._execute_exit(symbol, current_price, exit_reason)

    async def _execute_exit(self, symbol, price, reason):
        pos = self.portfolio.positions[symbol]
        if self.mode == "paper":
            log.info(f"[PAPER] EXIT {symbol} @ {price} ({reason})")
            self.portfolio.close_position(symbol, price)
        else:
            try:
                order_side = "sell" if pos.side == "long" else "buy"
                order = await self.exchange.create_market_order(
                    symbol, order_side, pos.size
                )
                log.info(f"[LIVE] EXIT {order} ({reason})")
                self.portfolio.close_position(symbol, float(order["average"]))
            except Exception as e:
                log.exception(f"Exit order failed: {e}")