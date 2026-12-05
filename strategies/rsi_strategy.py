"""RSI mean-reversion: buy oversold, sell overbought."""
import pandas as pd
import ta
from typing import Optional
from strategies.base import BaseStrategy, Signal


class RSIStrategy(BaseStrategy):
    name = "rsi"

    def __init__(self, params: dict):
        super().__init__(params)
        self.period = params.get("period", 14)
        self.oversold = params.get("oversold", 30)
        self.overbought = params.get("overbought", 70)
        self._last_side = None

    def on_candles(self, symbol: str, df: pd.DataFrame) -> Optional[Signal]:
        if len(df) < self.period + 5:
            return None
        rsi = ta.momentum.RSIIndicator(df["close"], window=self.period).rsi()
        curr = rsi.iloc[-1]
        prev = rsi.iloc[-2]
        price = float(df["close"].iloc[-1])

        if prev < self.oversold and curr >= self.oversold and self._last_side != "long":
            self._last_side = "long"
            return Signal("long", price, strength=(self.oversold - prev) / self.oversold,
                          reason=f"RSI bounce {curr:.1f}")
        if prev > self.overbought and curr <= self.overbought and self._last_side != "short":
            self._last_side = "short"
            return Signal("short", price, strength=(prev - self.overbought) / (100 - self.overbought),
                          reason=f"RSI fade {curr:.1f}")
        return None