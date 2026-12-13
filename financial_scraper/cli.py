"""Interfaz de línea de comandos.

Ejemplos::

    python -m financial_scraper AAPL
    python -m financial_scraper SAN --sources google yahoo --export xlsx sqlite
"""
from __future__ import annotations

import argparse
import logging
import sys
from concurrent.futures import ThreadPoolExecutor
from typing import Optional, Sequence

import pandas as pd

from financial_scraper import __version__
from financial_scraper.logging_config import setup_logging
from financial_scraper.models.results import SourceResult
from financial_scraper.processing.comparison import available_years, build_comparison_table
from financial_scraper.processing.filters import split_by_statement
from financial_scraper.sources.google_finance import GoogleFinanceSource
from financial_scraper.sources.macrotrends import MacrotrendsSource
from financial_scraper.sources.yahoo_finance import YahooFinanceSource
from financial_scraper.storage import exporters
from financial_scraper.storage.equivalences_db import initialize_database, load_equivalences

logger = logging.getLogger("financial_scraper.cli")

SOURCES = {
    "google": GoogleFinanceSource,
    "yahoo": YahooFinanceSource,
    "macrotrends": MacrotrendsSource,
}
STATEMENT_TITLES = {"income": "Cuenta de resultados", "balance": "Balance", "cashflow": "Flujo de caja"}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m financial_scraper",
        description="Descarga y compara estados financieros de Google Finance, Yahoo Finance y Macrotrends.",
    )
    parser.add_argument("ticker", help="Ticker bursátil, p. ej. AAPL, SAN o TEF")
    parser.add_argument("--sources", nargs="+", choices=list(SOURCES), default=list(SOURCES),
                        help="Fuentes a consultar (por defecto, las tres)")
    parser.add_argument("--export", nargs="+", choices=["xlsx", "sqlite"], default=[],
                        help="Exporta los datos a data/export/<TICKER>.<formato>")
    parser.add_argument("--no-compare", action="store_true",
                        help="No mostrar la tabla de datos equivalentes")
    parser.add_argument("--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def fetch_all(ticker: str, source_keys: Sequence[str]) -> dict[str, SourceResult]:
    """Consulta las fuentes en paralelo. Un fallo en una fuente no afecta a las demás."""
    with ThreadPoolExecutor(max_workers=len(source_keys)) as pool:
        futures = {key: pool.submit(SOURCES[key]().fetch, ticker) for key in source_keys}
        return {key: future.result() for key, future in futures.items()}


def _print_summary(results: dict[str, SourceResult]) -> None:
    print("\nResumen por fuente")
    for key, result in results.items():
        status = f"{len(result.data)} filas" if result.ok else "sin datos"
        line = f"  - {result.source.label:<15} {status}"
        if result.warning:
            line += f"  ({result.warning})"
        print(line)


def _print_comparison(source_data: dict[str, pd.DataFrame]) -> None:
    initialize_database()
    frames = split_by_statement(source_data)
    years = available_years(frames)
    equivalences = load_equivalences()
    with pd.option_context("display.max_columns", None, "display.width", 200):
        for statement, title in STATEMENT_TITLES.items():
            table = build_comparison_table(
                [eq for eq in equivalences if eq.statement == statement], frames.get(statement, {}), years
            )
            print(f"\n{title}\n{table.to_string(index=False)}")


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    setup_logging(args.log_level)
    ticker = args.ticker.strip().upper()

    results = fetch_all(ticker, args.sources)
    company = next((r.company_name for r in results.values() if r.company_name), None)
    print(f"\n{ticker}" + (f" - {company}" if company else ""))
    _print_summary(results)

    source_data = {key: results[key].data if key in results else pd.DataFrame() for key in SOURCES}
    if not any(r.ok for r in results.values()):
        print("\nNinguna fuente devolvió datos.")
        return 1

    if not args.no_compare:
        _print_comparison(source_data)

    exporter = {"xlsx": exporters.export_to_excel, "sqlite": exporters.export_to_sqlite}
    for fmt in args.export:
        path = exporter[fmt](source_data["google"], source_data["yahoo"], source_data["macrotrends"], ticker)
        print(f"\nExportado: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
