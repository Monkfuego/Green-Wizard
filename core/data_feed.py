"""Market data abstraction over ccxt."""
import pandas as pd
from typing import List, Optional
from utils.logger import get_logger

log = get_logger(__name__)


class DataFeed:
    def __init__(self, exchange, symbols: List[str], timeframe: str):
        self.exchange = exchange
        self.symbols = symbols
        self.timeframe = timeframe
        self._cache = {}

    async def get_candles(self, symbol: str, limit: int = 200) -> Optional[pd.DataFrame]:
        try:
            ohlcv = await self.exchange.fetch_ohlcv(
                symbol, self.timeframe, limit=limit
            )
            df = pd.DataFrame(
                ohlcv, columns=["timestamp", "open", "high", "low", "close", "volume"]
            )
            df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
            df.set_index("timestamp", inplace=True)
            self._cache[symbol] = df
            return df
        except Exception as e:
            log.exception(f"Failed to fetch {symbol}: {e}")
            return self._cache.get(symbol)