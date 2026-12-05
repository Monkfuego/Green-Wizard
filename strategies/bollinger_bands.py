"""Bollinger Bands: trade bounces off bands."""
import ta
from typing import Optional
from strategies.base import BaseStrategy, Signal


class BollingerBands(BaseStrategy):
    name = "bollinger_bands"

    def __init__(self, params: dict):
        super().__init__(params)
        self.period = params.get("period", 20)
        self.std = params.get("std_dev", 2.0)
        self._last_side = None

    def on_candles(self, symbol, df):
        if len(df) < self.period + 5:
            return None
        bb = ta.volatility.BollingerBands(
            df["close"], window=self.period, window_dev=self.std
        )
        upper, lower, mid = bb.bollinger_hband(), bb.bollinger_lband(), bb.bollinger_mavg()
        price = float(df["close"].iloc[-1])
        prev = float(df["close"].iloc[-2])

        # Bounce off lower band
        if prev <= lower.iloc[-2] and price > lower.iloc[-1] and self._last_side != "long":
            self._last_side = "long"
            return Signal("long", price, reason="BB lower bounce")
        # Rejection at upper band
        if prev >= upper.iloc[-2] and price < upper.iloc[-1] and self._last_side != "short":
            self._last_side = "short"
            return Signal("short", price, reason="BB upper rejection")
        return None