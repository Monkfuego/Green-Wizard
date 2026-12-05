"""Compare strategies head-to-head."""
from typing import List, Dict
from tabulate import tabulate


class StrategyComparator:
    def __init__(self, results: List[dict]):
        self.results = results

    def full_report(self) -> str:
        rows = []
        for r in self.results:
            m = r["metrics"]
            rows.append([
                r["strategy"], r["symbol"],
                f"{m['total_return']:.2%}",
                f"{m['sharpe']:.2f}",
                f"{m['max_drawdown']:.2%}",
                f"{m['win_rate']:.2%}",
                f"{m['profit_factor']:.2f}",
                m["total_trades"],
                f"{m['final_equity']:.2f}",
            ])
        headers = ["Strategy", "Symbol", "Return", "Sharpe", "MaxDD",
                   "WinRate", "PF", "Trades", "Equity"]
        table = tabulate(rows, headers=headers, tablefmt="grid")

        # Best strategy by Sharpe
        best = max(self.results, key=lambda r: r["metrics"]["sharpe"])
        summary = (
            f"\n🏆 Best strategy (Sharpe): {best['strategy']} on {best['symbol']}\n"
            f"   Return: {best['metrics']['total_return']:.2%} | "
            f"Sharpe: {best['metrics']['sharpe']:.2f} | "
            f"MaxDD: {best['metrics']['max_drawdown']:.2%}\n"
        )
        return table + summary

    def rank(self, by: str = "sharpe") -> List[dict]:
        return sorted(self.results, key=lambda r: r["metrics"].get(by, 0), reverse=True)