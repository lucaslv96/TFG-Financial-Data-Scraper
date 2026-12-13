"""Configuración del logging de la aplicación."""
from __future__ import annotations

import logging

LOG_FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"


def setup_logging(level: int | str = logging.INFO) -> None:
    """Configura el logging raíz una sola vez y silencia librerías muy verbosas."""
    if isinstance(level, str):
        level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(level=level, format=LOG_FORMAT)
    for noisy in ("selenium", "urllib3", "yfinance", "peewee", "matplotlib"):
        logging.getLogger(noisy).setLevel(max(level, logging.WARNING))
