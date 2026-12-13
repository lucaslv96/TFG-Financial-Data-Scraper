"""Parseo de Macrotrends y detección del bloqueo de Cloudflare."""
import pandas as pd

from financial_scraper.fetching.browser import is_cloudflare_page
from financial_scraper.sources.macrotrends import normalize_columns, parse_macrotrends_grid
from tests.conftest import read_fixture


def test_parse_grid(macrotrends_data):
    assert list(macrotrends_data.columns) == ["Datos", "2025", "2024", "2023", "2022"]
    revenue = macrotrends_data[macrotrends_data["Datos"] == "Revenue"].iloc[0]
    assert revenue["2025"] == "$416,161"
    assert len(macrotrends_data) == 3  # la fila vacía se descarta


def test_parse_grid_without_table():
    df = parse_macrotrends_grid("<html><body>nada</body></html>")
    assert df.empty and list(df.columns) == ["Datos"]


def test_normalize_columns_keeps_latest_years():
    df = pd.DataFrame([["Revenue", "1", "2", "3"]], columns=["Concepto", "2022-12-31", "2024-12-31", "2023-12-31"])
    out = normalize_columns(df, num_years=2)
    assert list(out.columns) == ["Datos", "2024", "2023"]


def test_cloudflare_page_detected_from_real_capture():
    text = read_fixture("macrotrends_cloudflare.txt")
    title = text.splitlines()[0].removeprefix("title: ")
    url = text.splitlines()[1].removeprefix("url: ")
    assert is_cloudflare_page(title, url, text)


def test_normal_page_not_detected_as_cloudflare():
    assert not is_cloudflare_page("Apple Revenue 2010-2025 | AAPL | MacroTrends",
                                  "https://www.macrotrends.net/stocks/charts/AAPL/apple/revenue",
                                  "Apple annual revenue for 2025 was $416.161B")
    assert is_cloudflare_page("", "https://www.macrotrends.net/?__cf_chl_rt_tk=abc", "")
