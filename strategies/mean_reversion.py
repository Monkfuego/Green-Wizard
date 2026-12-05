"""Z-score mean reversion."""
import numpy as np
from typing import Optional
from strategies.base import BaseStrategy, Signal


class MeanReversion(BaseStrategy):
    name = "mean_reversion"

    def __init__(self, params: dict):
        super().__init__(params)
        self.lookback = params.get("lookback", 20)
        self.entry_z = params.get("entry_z", 2.0)
        self.exit_z = params.get("exit_z", 0.5)
        self._last_side = None

    def on_candles(self, symbol, df):
        if len(df) < self.lookback + 2:
            return None
        closes = df["close"].iloc[-self.lookback:]
        mean, std = closes.mean(), closes.std()
        if std == 0:
            return None
        price = float(df["close"].iloc[-1])
        z = (price - mean) / std

        if z < -self.entry_z and self._last_side != "long":
            self._last_side = "long"
            return Signal("long", price, strength=min(abs(z) / 3, 1.0),
                          reason=f"Z={z:.2f} oversold")
        if z > self.entry_z and self._last_side != "short":
            self._last_side = "short"
            return Signal("short", price, strength=min(abs(z) / 3, 1.0),
                          reason=f"Z={z:.2f} overbought")
        if abs(z) < self.exit_z:
            self._last_side = None
        return None