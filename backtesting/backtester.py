"""Event-driven backtester with slippage & commission."""
import pandas as pd
from typing import Dict, List
from datetime import datetime

from core.portfolio import Portfolio
from core.risk_manager import RiskManager
from strategies import build_strategy
from backtesting.metrics import compute_metrics
from utils.logger import get_logger

log = get_logger(__name__)


class Backtester:
    def __init__(self, config: dict):
        self.config = config
        self.bt_cfg = config["backtest"]

    def _load_historical(self, symbol: str) -> pd.DataFrame:
        """Load historical data. Uses ccxt fetch_ohlcv with pagination."""
        import ccxt
        ex = ccxt.binance({"enableRateLimit": True})
        since = int(datetime.fromisoformat(self.bt_cfg["start_date"]).timestamp() * 1000)
        end = int(datetime.fromisoformat(self.bt_cfg["end_date"]).timestamp() * 1000)
        tf = self.config["trading"]["timeframe"]
        all_candles = []
        while since < end:
            candles = ex.fetch_ohlcv(symbol, tf, since=since, limit=1000)
            if not candles:
                break
            all_candles.extend(candles)
            since = candles[-1][0] + 1
        df = pd.DataFrame(all_candles,
                          columns=["timestamp", "open", "high", "low", "close", "volume"])
        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
        df.set_index("timestamp", inplace=True)
        df = df[~df.index.duplicated(keep="first")]
        return df

    def run_strategy(self, strategy_name: str, params: dict, symbol: str) -> dict:
        log.info(f"Backtesting {strategy_name} on {symbol}")
        df = self._load_historical(symbol)
        strat = build_strategy(strategy_name, params)
        portfolio = Portfolio(self.config["trading"]["initial_capital"],
                              self.config["trading"]["quote_currency"])
        risk = RiskManager(self.config["risk"], portfolio)

        commission = self.bt_cfg["commission_pct"]
        slippage = self.bt_cfg["slippage_pct"]

        # Walk-forward simulation
        min_bars = 50
        for i in range(min_bars, len(df)):
            window = df.iloc[:i + 1]
            price = float(window["close"].iloc[-1])
            sig = strat.on_candles(symbol, window)

            # Apply slippage
            if sig and sig.side in ("long", "short") and not portfolio.has_position(symbol):
                if risk.can_open(symbol, sig.side):
                    exec_price = price * (1 + slippage * (1 if sig.side == "long" else -1))
                    size = risk.position_size(symbol, exec_price)
                    notional = size * exec_price
                    portfolio.cash -= notional * (1 + commission)
                    portfolio.positions[symbol] = type("P", (), {
                        "symbol": symbol, "side": sig.side, "size": size,
                        "entry_price": exec_price, "opened_at": 0.0,
                        "pnl_pct": lambda self, p: (p - exec_price) / exec_price
                        if self.side == "long" else (exec_price - p) / exec_price,
                        "pnl_abs": lambda self, p: self.size * exec_price * self.pnl_pct(p),
                    })()

            # Check exits
            if portfolio.has_position(symbol):
                pos = portfolio.positions[symbol]
                pnl_pct = pos.pnl_pct(price)
                if pnl_pct <= -self.config["risk"]["stop_loss_pct"]:
                    exit_price = price * (1 - slippage * (1 if pos.side == "long" else -1))
                    proceeds = pos.size * exit_price * (1 - commission)
                    portfolio.cash += proceeds
                    del portfolio.positions[symbol]
                elif pnl_pct >= self.config["risk"]["take_profit_pct"]:
                    exit_price = price * (1 + slippage * (-1 if pos.side == "long" else 1))
                    proceeds = pos.size * exit_price * (1 - commission)
                    portfolio.cash += proceeds
                    del portfolio.positions[symbol]

            portfolio.snapshot({symbol: price})

        # Close any open position at end
        if portfolio.has_position(symbol):
            price = float(df["close"].iloc[-1])
            portfolio.close_position(symbol, price)

        metrics = compute_metrics(portfolio)
        return {
            "strategy": strategy_name,
            "params": params,
            "symbol": symbol,
            "metrics": metrics,
            "equity_curve": portfolio.equity_curve,
            "trades": portfolio.trade_history,
        }

    def run_all_strategies(self) -> List[dict]:
        results = []
        for strat_cfg in self.config["strategies"]["active"]:
            for symbol in self.config["trading"]["symbols"]:
                r = self.run_strategy(strat_cfg["name"], strat_cfg.get("params", {}), symbol)
                results.append(r)
        return results