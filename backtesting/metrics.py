"""Performance metrics."""
import numpy as np
from typing import Dict


def compute_metrics(portfolio) -> Dict[str, float]:
    eq = [e["equity"] for e in portfolio.equity_curve]
    if len(eq) < 2:
        return {"total_return": 0.0, "sharpe": 0.0, "max_drawdown": 0.0, "trades": 0}

    eq = np.array(eq)
    returns = np.diff(eq) / eq[:-1]
    total_return = (eq[-1] - eq[0]) / eq[0]

    # Max drawdown
    peak = np.maximum.accumulate(eq)
    dd = (eq - peak) / peak
    max_dd = float(dd.min())

    # Sharpe (annualized, assume hourly bars → 8760/year)
    sharpe = 0.0
    if returns.std() > 0:
        sharpe = float(returns.mean() / returns.std() * np.sqrt(8760))

    # Win rate
    trades = portfolio.trade_history
    wins = sum(1 for t in trades if t["pnl"] > 0)
    win_rate = wins / len(trades) if trades else 0.0

    # Profit factor
    gross_profit = sum(t["pnl"] for t in trades if t["pnl"] > 0)
    gross_loss = abs(sum(t["pnl"] for t in trades if t["pnl"] < 0))
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else float("inf")

    return {
        "total_return": total_return,
        "cagr": total_return,  # simplified
        "sharpe": sharpe,
        "max_drawdown": max_dd,
        "win_rate": win_rate,
        "profit_factor": profit_factor,
        "total_trades": len(trades),
        "final_equity": float(eq[-1]),
    }