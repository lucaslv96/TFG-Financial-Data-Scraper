"""Utilidades compartidas por los tests (sin red ni navegador)."""
from pathlib import Path

import pandas as pd
import pytest

from financial_scraper.sources.google_finance import combine_sections, parse_google_table
from financial_scraper.sources.macrotrends import parse_macrotrends_grid

FIXTURES = Path(__file__).parent / "fixtures"


def read_fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


@pytest.fixture
def google_data() -> pd.DataFrame:
    """Datos de Google Finance de AAPL tal como los devuelve el scraper (tablas reales)."""
    sections = [
        (prefix, parse_google_table(read_fixture(f"google_aapl_{name}.html")))
        for prefix, name in (("Income_", "income"), ("Balance_", "balance"), ("Cashflow_", "cashflow"))
    ]
    return combine_sections(sections)


@pytest.fixture
def macrotrends_data() -> pd.DataFrame:
    return parse_macrotrends_grid(read_fixture("macrotrends_income_synthetic.html"))


@pytest.fixture
def yahoo_data() -> pd.DataFrame:
    """Datos de Yahoo Finance en el formato de la aplicación (cifras reales de AAPL)."""
    return pd.DataFrame({
        "Datos": ["Operating Revenue", "Normalized EBITDA", "Stockholders Equity", "Operating Cash Flow"],
        "2026": [478834000000.0, 171486000000.0, 112093000000.0, 145097000000.0],
        "2025": [416161000000.0, 144748000000.0, 73733000000.0, 111482000000.0],
        "2024": [391035000000.0, 134661000000.0, 56950000000.0, 118254000000.0],
        "2023": [383285000000.0, 125820000000.0, 62146000000.0, 110543000000.0],
    })
