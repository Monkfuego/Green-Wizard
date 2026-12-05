import logging
import sys
from pathlib import Path

_LOGGER = None


def setup_logger(cfg: dict):
    global _LOGGER
    Path("logs").mkdir(exist_ok=True)
    Path("reports").mkdir(exist_ok=True)
    logging.basicConfig(
        level=getattr(logging, cfg.get("level", "INFO")),
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        handlers=[
            logging.FileHandler(cfg.get("file", "logs/quantforge.log")),
            logging.StreamHandler(sys.stdout),
        ],
    )
    _LOGGER = logging.getLogger("quantforge")


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)