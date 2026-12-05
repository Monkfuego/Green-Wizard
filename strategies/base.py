"""Abstract base strategy."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional
import pandas as pd


@dataclass
class Signal:
    side: str           # long | short | flat
    price: float
    strength: float = 1.0   # 0..1 confidence
    reason: str = ""


class BaseStrategy(ABC):
    name: str = "base"

    def __init__(self, params: dict):
        self.params = params

    @abstractmethod
    def on_candles(self, symbol: str, df: pd.DataFrame) -> Optional[Signal]:
        """Return a Signal when conditions are met, else None."""
        ...