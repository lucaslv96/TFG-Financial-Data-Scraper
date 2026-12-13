"""Reintentos con espera creciente para operaciones de red."""
from __future__ import annotations

import logging
import time
from typing import Callable, Tuple, Type, TypeVar

from financial_scraper import config

T = TypeVar("T")
logger = logging.getLogger(__name__)


def retry(
    func: Callable[[], T],
    *,
    attempts: int = config.RETRY_ATTEMPTS,
    base_delay: float = config.RETRY_BASE_DELAY,
    exceptions: Tuple[Type[BaseException], ...] = (Exception,),
    description: str = "operación",
) -> T:
    """Ejecuta ``func`` y la reintenta si lanza una de ``exceptions``.

    La espera entre intentos se duplica en cada fallo (base_delay, 2·base_delay…).
    Si se agotan los intentos se relanza la última excepción.
    """
    for attempt in range(1, attempts + 1):
        try:
            return func()
        except exceptions as exc:
            if attempt == attempts:
                raise
            delay = base_delay * 2 ** (attempt - 1)
            logger.warning("%s falló (intento %d/%d): %s. Reintentando en %.1f s.",
                           description, attempt, attempts, _first_line(exc), delay)
            time.sleep(delay)
    raise RuntimeError("unreachable")  # pragma: no cover


def _first_line(exc: BaseException) -> str:
    text = str(exc).strip()
    return text.splitlines()[0] if text else exc.__class__.__name__
