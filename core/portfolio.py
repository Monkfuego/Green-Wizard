"""Portfolio & position tracking."""
from dataclasses import dataclass, field
from typing import Dict, Optional
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class Position:
    symbol: str
    side: str          # long | short
    size: float
    entry_price: float
    opened_at: float = 0.0

    def pnl_pct(self, current_price: float) -> float:
        if self.side == "long":
            return (current_price - self.entry_price) / self.entry_price
        return (self.entry_price - current_price) / self.entry_price

    def pnl_abs(self, current_price: float) -> float:
        return self.size * self.entry_price * self.pnl_pct(current_price)


class Portfolio:
    def __init__(self, initial_capital: float, quote: str):
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.quote = quote
        self.positions: Dict[str, Position] = {}
        self.trade_history = []
        self.equity_curve = []

    def has_position(self, symbol: str) -> bool:
        return symbol in self.positions

    def open_position(self, symbol, side, size, price):
        notional = size * price
        if notional > self.cash:
            log.warning(f"Insufficient cash for {symbol}")
            return
        self.cash -= notional
        self.positions[symbol] = Position(symbol, side, size, price)
        log.info(f"Opened {side} {size} {symbol} @ {price} | Cash: {self.cash:.2f}")

    def close_position(self, symbol, price):
        pos = self.positions.pop(symbol)
        pnl = pos.pnl_abs(price)
        self.cash += pos.size * price + pnl
        self.trade_history.append({
            "symbol": symbol, "side": pos.side, "size": pos.size,
            "entry": pos.entry_price, "exit": price, "pnl": pnl
        })
        log.info(f"Closed {symbol} | PnL: {pnl:.2f} | Cash: {self.cash:.2f}")

    def equity(self, prices: Dict[str, float]) -> float:
        pos_value = sum(
            p.size * prices.get(sym, p.entry_price)
            for sym, p in self.positions.items()
        )
        return self.cash + pos_value

    def snapshot(self, prices: Dict[str, float]):
        self.equity_curve.append({
            "equity": self.equity(prices),
            "cash": self.cash,
            "open_positions": len(self.positions),
        })