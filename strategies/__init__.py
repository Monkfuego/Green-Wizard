from strategies.sma_crossover import SMACrossover
from strategies.rsi_strategy import RSIStrategy
from strategies.macd_strategy import MACDStrategy
from strategies.bollinger_bands import BollingerBands
from strategies.mean_reversion import MeanReversion

_REGISTRY = {
    "sma_crossover": SMACrossover,
    "rsi": RSIStrategy,
    "macd": MACDStrategy,
    "bollinger_bands": BollingerBands,
    "mean_reversion": MeanReversion,
}


def build_strategy(name: str, params: dict):
    cls = _REGISTRY.get(name)
    if cls is None:
        raise ValueError(f"Unknown strategy: {name}. Available: {list(_REGISTRY)}")
    return cls(params)