"""Exportación e importación de los datos de las tres fuentes en Excel y SQLite.

Formato (compatible con los archivos generados por la versión original):

* Excel: una hoja por fuente ('Google Finance', 'Yahoo Finance', 'Macrotrends').
* SQLite: una tabla por fuente ('google_finance', 'yahoo_finance', 'macrotrends').

Todas con una columna 'Datos' (concepto) y una columna por ejercicio.
"""
from __future__ import annotations

import logging
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import NamedTuple, Optional

import pandas as pd

from financial_scraper import config

logger = logging.getLogger(__name__)

EXCEL_SHEETS = {"google": "Google Finance", "yahoo": "Yahoo Finance", "macrotrends": "Macrotrends"}
SQLITE_TABLES = {"google": "google_finance", "yahoo": "yahoo_finance", "macrotrends": "macrotrends"}
_GOOGLE_PREFIX_RE = r"^(Income_|Balance_|Cashflow_)"


def _str_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Excel devuelve los años como enteros; la aplicación los usa como texto ('2026')."""
    df.columns = [str(c) for c in df.columns]
    return df


class SourceFrames(NamedTuple):
    google: pd.DataFrame
    yahoo: pd.DataFrame
    macrotrends: pd.DataFrame


def _for_export(google: Optional[pd.DataFrame], yahoo: Optional[pd.DataFrame],
                macrotrends: Optional[pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """DataFrames a exportar (solo los que tienen datos), con Google en formato 'Datos'."""
    frames: dict[str, pd.DataFrame] = {}
    if google is not None and not google.empty:
        if "Datos" in google.columns:
            out = google.copy()
        else:
            out = google.reset_index().rename(columns={"index": "Datos"})
        out["Datos"] = out["Datos"].astype(str).str.replace(_GOOGLE_PREFIX_RE, "", regex=True)
        frames["google"] = out
    if yahoo is not None and not yahoo.empty:
        frames["yahoo"] = yahoo
    if macrotrends is not None and not macrotrends.empty:
        frames["macrotrends"] = macrotrends
    return frames


def export_to_excel(google, yahoo, macrotrends, ticker: str, export_dir: Optional[Path] = None) -> Path:
    """Escribe ``<ticker>.xlsx`` con una hoja por fuente y devuelve la ruta."""
    export_dir = Path(export_dir or config.EXPORT_DIR)
    export_dir.mkdir(parents=True, exist_ok=True)
    path = export_dir / f"{ticker}.xlsx"
    frames = _for_export(google, yahoo, macrotrends)
    if not frames:
        raise ValueError("No hay datos para exportar")
    with pd.ExcelWriter(path) as writer:
        for key, df in frames.items():
            df.to_excel(writer, sheet_name=EXCEL_SHEETS[key], index=False)
    logger.info("Exportado %s", path)
    return path


def export_to_sqlite(google, yahoo, macrotrends, ticker: str, export_dir: Optional[Path] = None) -> Path:
    """Escribe ``<ticker>.sqlite`` con una tabla por fuente y devuelve la ruta."""
    export_dir = Path(export_dir or config.EXPORT_DIR)
    export_dir.mkdir(parents=True, exist_ok=True)
    path = export_dir / f"{ticker}.sqlite"
    frames = _for_export(google, yahoo, macrotrends)
    if not frames:
        raise ValueError("No hay datos para exportar")
    with closing(sqlite3.connect(path)) as conn:
        for key, df in frames.items():
            df.to_sql(SQLITE_TABLES[key], conn, if_exists="replace", index=False)
    logger.info("Exportado %s", path)
    return path


def import_from_excel(path: Path) -> SourceFrames:
    """Lee un archivo exportado; las hojas que falten se devuelven vacías."""
    try:
        frames = {}
        with pd.ExcelFile(path) as xls:
            for key, sheet in EXCEL_SHEETS.items():
                frames[key] = _str_columns(pd.read_excel(xls, sheet_name=sheet)) if sheet in xls.sheet_names else pd.DataFrame()
        return SourceFrames(**frames)
    except Exception as exc:
        raise ValueError(f"Error al importar archivo Excel: {exc}") from exc


def import_from_sqlite(path: Path) -> SourceFrames:
    """Lee un archivo exportado; las tablas que falten se devuelven vacías."""
    try:
        frames = {}
        with closing(sqlite3.connect(path)) as conn:
            existing = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            for key, table in SQLITE_TABLES.items():
                frames[key] = pd.read_sql_query(f"SELECT * FROM {table}", conn) if table in existing else pd.DataFrame()
        return SourceFrames(**frames)
    except Exception as exc:
        raise ValueError(f"Error al importar archivo SQLite: {exc}") from exc


def import_file(path: Path) -> SourceFrames:
    """Importa un .xlsx o .sqlite según su extensión."""
    suffix = Path(path).suffix.lower()
    if suffix == ".xlsx":
        return import_from_excel(path)
    if suffix == ".sqlite":
        return import_from_sqlite(path)
    raise ValueError("Formato de archivo no soportado.")
