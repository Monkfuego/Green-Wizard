"""QuantForge — Entry Point"""
import os
import sys
import yaml
import asyncio
import argparse
from pathlib import Path
from dotenv import load_dotenv

from core.engine import TradingEngine
from backtesting.backtester import Backtester
from analysis.comparator import StrategyComparator
from analysis.visualizer import Visualizer
from utils.logger import setup_logger

load_dotenv()


def load_config(path: str = "config.yaml") -> dict:
    with open(path, "r") as f:
        raw = f.read()
    # Expand env vars like ${VAR}
    for key, val in os.environ.items():
        raw = raw.replace(f"${{{key}}}", val)
    return yaml.safe_load(raw)


def parse_args():
    p = argparse.ArgumentParser(description="QuantForge Trading Framework")
    p.add_argument("--mode", choices=["paper", "live", "backtest", "compare"],
                   default=None, help="Override config mode")
    p.add_argument("--config", default="config.yaml")
    p.add_argument("--symbol", default=None, help="Single symbol override")
    return p.parse_args()


async def run_live_or_paper(engine: TradingEngine):
    await engine.start()
    try:
        while True:
            await asyncio.sleep(1)
    except (KeyboardInterrupt, asyncio.CancelledError):
        await engine.stop()


def run_backtest(config: dict):
    bt = Backtester(config)
    results = bt.run_all_strategies()
    Visualizer.plot_equity_curves(results)
    Visualizer.print_summary_table(results)
    return results


def run_comparison(config: dict):
    results = run_backtest(config)
    comparator = StrategyComparator(results)
    report = comparator.full_report()
    print(report)
    Visualizer.plot_comparison_radar(results)


def main():
    args = parse_args()
    config = load_config(args.config)
    if args.mode:
        config["mode"] = args.mode
    if args.symbol:
        config["trading"]["symbols"] = [args.symbol]

    setup_logger(config["logging"])

    mode = config["mode"]
    if mode == "backtest":
        run_backtest(config)
    elif mode == "compare":
        run_comparison(config)
    elif mode in ("paper", "live"):
        if mode == "live":
            print("\n" + "=" * 60)
            print("⚠️  LIVE TRADING MODE — REAL MONEY AT RISK  ⚠️")
            print("=" * 60)
            confirm = input("Type 'YES' to confirm: ")
            if confirm != "YES":
                sys.exit(0)
        engine = TradingEngine(config)
        asyncio.run(run_live_or_paper(engine))
    else:
        print(f"Unknown mode: {mode}")
        sys.exit(1)


if __name__ == "__main__":
    main()