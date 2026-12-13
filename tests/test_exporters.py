"""Exportación e importación en Excel y SQLite."""
import pandas as pd
import pytest

from financial_scraper.storage import exporters


@pytest.mark.parametrize("export, ext", [(exporters.export_to_excel, "xlsx"),
                                         (exporters.export_to_sqlite, "sqlite")])
def test_roundtrip(tmp_path, google_data, yahoo_data, macrotrends_data, export, ext):
    path = export(google_data, yahoo_data, macrotrends_data, "AAPL", export_dir=tmp_path)
    assert path == tmp_path / f"AAPL.{ext}"

    frames = exporters.import_file(path)
    assert list(frames.google.columns) == ["Datos", "2026", "2025", "2024", "2023"]
    assert "Ingresos" in frames.google["Datos"].tolist()  # sin prefijo de sección
    assert frames.yahoo["Datos"].tolist() == yahoo_data["Datos"].tolist()
    assert "2025" in frames.macrotrends.columns


def test_export_only_available_sources(tmp_path, yahoo_data):
    path = exporters.export_to_sqlite(None, yahoo_data, pd.DataFrame(), "X", export_dir=tmp_path)
    frames = exporters.import_file(path)
    assert frames.google.empty and frames.macrotrends.empty and not frames.yahoo.empty


def test_export_without_data_raises(tmp_path):
    with pytest.raises(ValueError):
        exporters.export_to_excel(None, None, None, "X", export_dir=tmp_path)


def test_import_unsupported_format(tmp_path):
    with pytest.raises(ValueError):
        exporters.import_file(tmp_path / "datos.csv")
