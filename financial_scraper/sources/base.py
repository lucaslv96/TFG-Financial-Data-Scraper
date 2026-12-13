"""Interfaz común de las fuentes de datos."""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod

from financial_scraper.models.results import Source, SourceResult


class DataSource(ABC):
    """Fuente de estados financieros.

    Las subclases implementan :meth:`_fetch`. :meth:`fetch` la envuelve para que
    un fallo en una fuente nunca se propague: se registra y se devuelve un
    resultado vacío con un aviso, de modo que las demás fuentes siguen adelante.
    """

    source: Source

    def __init__(self) -> None:
        self.logger = logging.getLogger(self.__class__.__module__)

    def fetch(self, ticker: str) -> SourceResult:
        ticker = ticker.strip().upper()
        try:
            result = self._fetch(ticker)
        except Exception as exc:  # noqa: BLE001 - una fuente no debe tumbar la aplicación
            self.logger.exception("Error inesperado consultando %s para %s", self.source.label, ticker)
            return SourceResult(self.source, ticker,
                                warning=f"Error al consultar {self.source.label}: {exc.__class__.__name__}")
        if result.data.empty and not result.warning:
            self.logger.warning("%s no devolvió datos para %s.", self.source.label, ticker)
        else:
            self.logger.info("%s: %d filas para %s.", self.source.label, len(result.data), ticker)
        return result

    @abstractmethod
    def _fetch(self, ticker: str) -> SourceResult:
        """Obtiene los datos del ticker (puede lanzar excepciones)."""
