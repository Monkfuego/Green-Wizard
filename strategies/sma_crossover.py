"""Golden/Death cross: fast SMA vs slow SMA."""
import pandas as pd
from typing import Optional
from strategies.base import BaseStrategy, Signal


class SMACrossover(BaseStrategy):
    name = "sma_crossover"

    def __init__(self, params: dict):
        super().__init__(params)
        self.fast = params.get("fast", 10)
        self.slow = params.get("slow", 30)
        self._last_side = None

    def on_candles(self, symbol: str, df: pd.DataFrame) -> Optional[Signal]:
        if len(df) < self.slow + 2:
            return None
        df = df.copy()
        df["fast"] = df["close"].rolling(self.fast).mean()
        df["slow"] = df["close"].rolling(self.slow).mean()

        prev_fast, curr_fast = df["fast"].iloc[-2], df["fast"].iloc[-1]
        prev_slow, curr_slow = df["slow"].iloc[-2], df["slow"].iloc[-1]
        price = float(df["close"].iloc[-1])

        # Golden cross
        if prev_fast <= prev_slow and curr_fast > curr_slow and self._last_side != "long":
            self._last_side = "long"
            return Signal("long", price, reason="golden_cross")
        # Death cross
        if prev_fast >= prev_slow and curr_fast < curr_slow and self._last_side != "short":
            self._last_side = "short"
            return Signal("short", price, reason="death_cross")
        return None