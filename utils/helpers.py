"""Misc utilities."""
import time
from datetime import datetime


def now_ms() -> int:
    return int(time.time() * 1000)


def utc_now() -> datetime:
    return datetime.utcnow()


def fmt_price(p: float) -> str:
    return f"${p:,.2f}"