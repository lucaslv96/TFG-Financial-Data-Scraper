"""Yahoo Finance a través de la librería yfinance (no requiere scraping)."""
from __future__ import annotations

from typing import Iterable, Optional

import pandas as pd
import yfinance as yf

from financial_scraper import config
from financial_scraper.fetching.retry import retry
from financial_scraper.models.results import Source, SourceResult
from financial_scraper.sources.base import DataSource

# Orden en el que se concatenan los estados en el DataFrame combinado
_STATEMENT_ORDER = ("balance", "income", "cashflow")


def format_statement(raw: pd.DataFrame, num_years: int = config.NUM_YEARS) -> pd.DataFrame:
    """Convierte un estado de yfinance (conceptos × fechas) al formato de la aplicación.

    yfinance devuelve las columnas de la más reciente a la más antigua; se toman
    las ``num_years`` primeras, se renombran al año ('2026', …) y el concepto pasa
    a la columna 'Datos'.
    """
    if raw is None or raw.empty:
        return pd.DataFrame(columns=["Datos"])
    data = raw.iloc[:, :num_years].copy()
    data.columns = [str(col.year) for col in data.columns]
    data = data.reset_index()
    return data.rename(columns={data.columns[0]: "Datos"})


class YahooFinanceSource(DataSource):
    source = Source.YAHOO

    def __init__(self, market_suffixes: Iterable[str] = config.YAHOO_MARKET_SUFFIXES) -> None:
        super().__init__()
        self.market_suffixes = tuple(market_suffixes)

    def _fetch(self, ticker: str) -> SourceResult:
        data = self.get_combined_statements(ticker)
        company = self.get_company_name(ticker) if not data.empty else None
        return SourceResult(self.source, ticker, data=data, company_name=company)

    # ------------------------------------------------------------------
    # API pública
    # ------------------------------------------------------------------
    def get_statement(self, ticker: str, statement: str) -> pd.DataFrame:
        """Devuelve un estado ('balance', 'income' o 'cashflow') ya formateado.

        Si el ticker sin sufijo no tiene datos, prueba los sufijos de mercado
        configurados (.MC, .DE, …).
        """
        if statement not in _STATEMENT_ORDER:
            raise ValueError(f"Tipo de estado desconocido: {statement}")
        for symbol in (ticker, *(ticker + s for s in self.market_suffixes)):
            raw = self._download(symbol, statement)
            if raw is not None and not raw.empty:
                if symbol != ticker:
                    self.logger.info("Yahoo Finance: usando %s para %s.", symbol, ticker)
                return format_statement(raw)
        return pd.DataFrame(columns=["Datos"])

    def get_combined_statements(self, ticker: str) -> pd.DataFrame:
        """Balance, cuenta de resultados y flujo de caja concatenados (columna 'Datos' + años)."""
        frames = [self.get_statement(ticker, s) for s in _STATEMENT_ORDER]
        frames = [f for f in frames if not f.empty]
        if not frames:
            return pd.DataFrame(columns=["Datos"])
        return pd.concat(frames, axis=0).reset_index(drop=True)

    def get_company_name(self, ticker: str) -> Optional[str]:
        """Nombre largo de la empresa, o None si no se encuentra."""
        for symbol in (ticker, *(ticker + s for s in self.market_suffixes)):
            try:
                name = yf.Ticker(symbol).info.get("longName")
            except Exception as exc:  # noqa: BLE001 - yfinance lanza excepciones variadas
                self.logger.debug("Yahoo Finance: sin nombre para %s (%s)", symbol, exc)
                continue
            if name:
                return name
        return None

    # ------------------------------------------------------------------
    def _download(self, symbol: str, statement: str) -> Optional[pd.DataFrame]:
        def _get() -> pd.DataFrame:
            company = yf.Ticker(symbol)
            return {"balance": company.balance_sheet,
                    "income": company.financials,
                    "cashflow": company.cashflow}[statement]
        try:
            return retry(_get, attempts=2, description=f"Yahoo Finance {symbol} ({statement})")
        except Exception as exc:  # noqa: BLE001
            self.logger.debug("Yahoo Finance: error con %s: %s", symbol, exc)
            return None
