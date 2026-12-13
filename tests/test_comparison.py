"""Tabla comparativa de datos equivalentes."""

from financial_scraper.processing.comparison import Equivalence, available_years, build_comparison_table
from financial_scraper.processing.filters import split_by_statement

REVENUE = Equivalence("income", "Ingresos", "Ingresos", "Ingresos (Yahoo)", "Operating Revenue",
                      "Revenue", "Revenue")
EBITDA = Equivalence("income", "EBITDA", "EBITDA", "Normalized EBITDA", "Normalized EBITDA",
                     "EBITDA", "EBITDA")


def _frames(google_data, yahoo_data, macrotrends_data):
    return split_by_statement({"google": google_data, "yahoo": yahoo_data, "macrotrends": macrotrends_data})


def test_available_years(google_data, yahoo_data, macrotrends_data):
    frames = _frames(google_data, yahoo_data, macrotrends_data)
    assert available_years(frames) == ["2026", "2025", "2024", "2023"]
    assert available_years(frames, limit=2) == ["2026", "2025"]


def test_build_comparison_table(google_data, yahoo_data, macrotrends_data):
    frames = _frames(google_data, yahoo_data, macrotrends_data)["income"]
    table = build_comparison_table([REVENUE, EBITDA], frames, ["2026", "2025"])
    assert list(table.columns) == ["Fuente", "Datos", "2026", "2025"]
    assert len(table) == 7  # 2 grupos de 3 filas + 1 separador
    assert table["Fuente"].tolist()[:3] == ["Google", "Yahoo", "Macrotrends"]
    assert table.loc[0, "2026"].replace("\xa0", " ") == "478,83 mil M"
    assert table.loc[1, "Datos"] == "Ingresos (Yahoo)"  # se muestra la etiqueta, se busca el campo
    assert table.loc[1, "2026"] == 478834000000.0
    assert table.loc[2, "2026"] == "N/A"  # Macrotrends no tiene 2026
    assert table.loc[2, "2025"] == "$416,161"
    assert table.loc[3].tolist() == ["", "", "", ""]


def test_build_comparison_table_without_data():
    table = build_comparison_table([REVENUE], {}, ["2026"])
    assert table["2026"].tolist() == ["N/A", "N/A", "N/A"]


def test_build_comparison_table_no_equivalences():
    assert build_comparison_table([], {}, ["2026"]).empty
