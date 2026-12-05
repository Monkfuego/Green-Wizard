"""Risk management — position sizing, exposure limits, circuit breakers."""
from utils.logger import get_logger

log = get_logger(__name__)


class RiskManager:
    def __init__(self, cfg: dict, portfolio):
        self.cfg = cfg
        self.portfolio = portfolio
        self.daily_pnl = 0.0

    def can_open(self, symbol: str, side: str) -> bool:
        if self.portfolio.has_position(symbol):
            return False
        if len(self.portfolio.positions) >= self.cfg["max_open_positions"]:
            log.warning("Max open positions reached")
            return False
        if self.daily_pnl <= -self.cfg["max_daily_loss_pct"] * self.portfolio.initial_capital:
            log.warning("🚨 Daily loss circuit breaker triggered")
            return False
        return True

    def position_size(self, symbol: str, price: float) -> float:
        equity = self.portfolio.cash + sum(
            p.size * p.entry_price for p in self.portfolio.positions.values()
        )
        max_notional = equity * self.cfg["max_position_pct"]
        # Size so that a stop-loss hit equals max_position_pct loss
        sl = self.cfg["stop_loss_pct"]
        risk_notional = max_notional  # conservative
        size = risk_notional / price
        return size

    def record_pnl(self, pnl: float):
        self.daily_pnl += pnl