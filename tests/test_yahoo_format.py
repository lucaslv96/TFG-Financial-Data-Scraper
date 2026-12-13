"""Conversión de los estados de yfinance al formato de la aplicación."""
import pandas as pd

from financial_scraper.sources.yahoo_finance import format_statement


def _raw_statement() -> pd.DataFrame:
    dates = pd.to_datetime(["2026-09-30", "2025-09-30", "2024-09-30", "2023-09-30", "2022-09-30"])
    return pd.DataFrame(
        [[1.0, 2.0, 3.0, 4.0, 5.0], [10.0, 20.0, 30.0, 40.0, 50.0]],
        index=["Operating Revenue", "Normalized EBITDA"],
        columns=dates,
    )


def test_format_statement_columns_and_rows():
    df = format_statement(_raw_statement())
    assert list(df.columns) == ["Datos", "2026", "2025", "2024", "2023"]
    assert df["Datos"].tolist() == ["Operating Revenue", "Normalized EBITDA"]
    assert df.loc[0, "2026"] == 1.0


def test_format_statement_num_years():
    assert list(format_statement(_raw_statement(), num_years=2).columns) == ["Datos", "2026", "2025"]


def test_format_empty_statement():
    df = format_statement(pd.DataFrame())
    assert df.empty and list(df.columns) == ["Datos"]
