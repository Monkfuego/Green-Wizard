"""MACD histogram crossover."""
import ta
from typing import Optional
from strategies.base import BaseStrategy, Signal


class MACDStrategy(BaseStrategy):
    name = "macd"

    def __init__(self, params: dict):
        super().__init__(params)
        self.fast = params.get("fast", 12)
        self.slow = params.get("slow", 26)
        self.signal = params.get("signal", 9)
        self._last_side = None

    def on_candles(self, symbol, df):
        if len(df) < self.slow + self.signal + 5:
            return None
        macd = ta.trend.MACD(df["close"], window_slow=self.slow,
                             window_fast=self.fast, window_sign=self.signal)
        hist = macd.macd_diff()
        price = float(df["close"].iloc[-1])

        if hist.iloc[-2] < 0 and hist.iloc[-1] > 0 and self._last_side != "long":
            self._last_side = "long"
            return Signal("long", price, reason="MACD bullish cross")
        if hist.iloc[-2] > 0 and hist.iloc[-1] < 0 and self._last_side != "short":
            self._last_side = "short"
            return Signal("short", price, reason="MACD bearish cross")
        return None