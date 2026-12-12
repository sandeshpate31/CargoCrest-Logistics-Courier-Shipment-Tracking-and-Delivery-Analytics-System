"""Logging utility for CargoCrest ETL and CLI operations."""

import logging
from datetime import datetime
from pathlib import Path


def get_logger(name: str, log_dir: Path) -> logging.Logger:
    """Configure and return a file + console logger using pathlib."""
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"cargocrest_{datetime.now().strftime('%Y%m%d')}.log"

    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger
