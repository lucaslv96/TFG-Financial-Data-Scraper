"""Parseo de las tablas de la pestaña Finanzas de Google Finance (HTML real capturado)."""
import pandas as pd

from financial_scraper.sources.google_finance import combine_sections, parse_google_table, strip_prefix
from tests.conftest import read_fixture


def test_parse_income_table():
    df = parse_google_table(read_fixture("google_aapl_income.html"))
    assert list(df.columns) == ["2026", "2025", "2024", "2023"]
    assert df.loc["Ingresos", "2026"].replace("\xa0", " ") == "478,83 mil M"
    assert "EBITDA" in df.index


def test_parse_respects_num_years():
    df = parse_google_table(read_fixture("google_aapl_balance.html"), num_years=2)
    assert list(df.columns) == ["2026", "2025"]


def test_parse_invalid_html_returns_empty():
    assert parse_google_table("").empty
    assert parse_google_table("<div>sin tabla</div>").empty


def test_combine_sections_prefixes_index(google_data):
    assert "Income_Ingresos" in google_data.index
    assert "Balance_Patrimonio total" in google_data.index
    assert "Cashflow_Flujo de efectivo de operaciones" in google_data.index
    # "Ingresos netos" aparece en dos secciones: se conserva solo la primera
    assert "Income_Ingresos netos" in google_data.index
    assert "Cashflow_Ingresos netos" not in google_data.index


def test_combine_sections_ignores_empty():
    df = parse_google_table(read_fixture("google_aapl_income.html"))
    combined = combine_sections([("Income_", df), ("Balance_", pd.DataFrame())])
    assert len(combined) == len(df.dropna(how="all"))


def test_strip_prefix():
    names = pd.Series(["Income_Ingresos", "Balance_Activos totales", "EBITDA"])
    assert strip_prefix(names).tolist() == ["Ingresos", "Activos totales", "EBITDA"]
