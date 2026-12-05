"""Plotting utilities."""
from typing import List
import plotly.graph_objects as go
from plotly.subplots import make_subplots


class Visualizer:
    @staticmethod
    def plot_equity_curves(results: List[dict]):
        fig = go.Figure()
        for r in results:
            eq = [e["equity"] for e in r["equity_curve"]]
            fig.add_trace(go.Scatter(
                y=eq, name=f"{r['strategy']} ({r['symbol']})", mode="lines"
            ))
        fig.update_layout(
            title="Equity Curves", yaxis_title="Equity (USDT)",
            xaxis_title="Bar", template="plotly_dark"
        )
        fig.write_html("reports/equity_curves.html")
        print("📊 Saved reports/equity_curves.html")

    @staticmethod
    def plot_comparison_radar(results: List[dict]):
        metrics = ["total_return", "sharpe", "win_rate", "profit_factor"]
        # Normalize each metric 0..1
        maxes = {m: max(r["metrics"][m] for r in results) or 1 for m in metrics}
        fig = go.Figure()
        for r in results:
            vals = [r["metrics"][m] / maxes[m] for m in metrics]
            vals.append(vals[0])  # close the radar
            fig.add_trace(go.Scatterpolar(
                r=vals, theta=metrics + [metrics[0]],
                name=f"{r['strategy']} ({r['symbol']})"
            ))
        fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, 1])),
                          title="Strategy Comparison", template="plotly_dark")
        fig.write_html("reports/radar.html")
        print("📊 Saved reports/radar.html")

    @staticmethod
    def print_summary_table(results: List[dict]):
        from analysis.comparator import StrategyComparator
        print(StrategyComparator(results).full_report())