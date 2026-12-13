"""Filtrado de los datos de cada fuente por tipo de estado."""
import pandas as pd

from financial_scraper.processing.filters import (
    filter_google, filter_macrotrends, filter_yahoo, split_by_statement,
)


def test_filter_google_income(google_data):
    df = filter_google(google_data, "income")
    assert "Datos" in df.columns
    assert "Ingresos" in df["Datos"].tolist()
    assert not df["Datos"].str.startswith(("Income_", "Balance_", "Cashflow_")).any()


def test_filter_google_net_income_belongs_to_each_section(google_data):
    income = filter_google(google_data, "income").set_index("Datos")
    cashflow = filter_google(google_data, "cashflow").set_index("Datos")
    assert income.loc["Ingresos netos", "2026"] == cashflow.loc["Ingresos netos", "2026"]


def test_filter_google_imported_format(google_data):
    imported = google_data.reset_index().rename(columns={"index": "Datos"})
    df = filter_google(imported, "balance")
    assert "Patrimonio total" in df["Datos"].tolist()


def test_filter_yahoo(yahoo_data):
    assert filter_yahoo(yahoo_data, "income")["Datos"].tolist() == ["Operating Revenue", "Normalized EBITDA"]
    assert filter_yahoo(yahoo_data, "balance")["Datos"].tolist() == ["Stockholders Equity"]


def test_filter_yahoo_keyword_fallback():
    df = pd.DataFrame({"Datos": ["Some Custom Revenue Line"], "2026": [1]})
    assert not filter_yahoo(df, "income").empty


def test_filter_macrotrends(macrotrends_data):
    assert filter_macrotrends(macrotrends_data, "income")["Datos"].tolist()[:2] == ["Revenue", "EBITDA"]
    assert filter_macrotrends(macrotrends_data, "balance").empty


def test_split_by_statement_handles_missing_sources(google_data):
    frames = split_by_statement({"google": google_data, "yahoo": pd.DataFrame(), "macrotrends": None})
    assert set(frames) == {"balance", "cashflow", "income"}
    assert not frames["income"]["google"].empty
    assert frames["income"]["yahoo"].empty and frames["income"]["macrotrends"].empty
