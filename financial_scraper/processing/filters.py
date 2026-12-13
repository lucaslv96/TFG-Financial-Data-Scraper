"""Filtrado de los datos de cada fuente por tipo de estado financiero.

Son funciones puras: trabajan sobre datos ya descargados o importados y nunca
hacen peticiones de red.
"""
from __future__ import annotations

import pandas as pd

from financial_scraper.models.field_catalog import (
    GOOGLE_ITEMS, MACROTRENDS_ITEMS, YAHOO_FALLBACK_KEYWORDS, YAHOO_ITEMS,
)

_GOOGLE_PREFIXES = ("Income_", "Balance_", "Cashflow_")
_GOOGLE_PREFIX_RE = r"^(Income_|Balance_|Cashflow_)"


def empty_frame() -> pd.DataFrame:
    """DataFrame vacío con la columna de conceptos 'Datos'."""
    return pd.DataFrame(columns=["Datos"])


def filter_google(df: pd.DataFrame, statement: str) -> pd.DataFrame:
    """Filas de Google Finance del tipo indicado, con una columna 'Datos'.

    Acepta tanto el formato del scraper (conceptos con prefijo en el índice) como
    el importado de Excel/SQLite (columna 'Datos').
    """
    if df is None or df.empty or statement not in GOOGLE_ITEMS:
        return pd.DataFrame()
    items = GOOGLE_ITEMS[statement]

    if "Datos" in df.columns:
        clean = df.copy()
        clean["Datos"] = clean["Datos"].astype(str).str.replace(_GOOGLE_PREFIX_RE, "", regex=True)
        return clean[clean["Datos"].isin(items)].drop_duplicates(subset="Datos", keep="first")

    selected = []
    for item in items:
        for candidate in (item, *(prefix + item for prefix in _GOOGLE_PREFIXES)):
            if candidate in df.index and candidate not in selected:
                selected.append(candidate)
                break
    if not selected:
        return empty_frame()

    filtered = df.loc[selected].reset_index().rename(columns={"index": "Datos"})
    filtered["Datos"] = filtered["Datos"].astype(str).str.replace(_GOOGLE_PREFIX_RE, "", regex=True)
    return filtered


def filter_yahoo(df: pd.DataFrame, statement: str) -> pd.DataFrame:
    """Filas de Yahoo Finance del tipo indicado.

    Si ningún concepto coincide exactamente (p.ej. un archivo importado con otros
    nombres), se usan palabras clave del tipo de estado.
    """
    if df is None or df.empty or "Datos" not in df.columns or statement not in YAHOO_ITEMS:
        return empty_frame()
    names = df["Datos"].astype(str)
    filtered = df[names.isin(YAHOO_ITEMS[statement])]
    if filtered.empty:
        keywords = "|".join(YAHOO_FALLBACK_KEYWORDS[statement])
        filtered = df[names.str.contains(keywords, case=False, na=False)]
    return filtered.drop_duplicates(subset="Datos", keep="first")


def filter_macrotrends(df: pd.DataFrame, statement: str) -> pd.DataFrame:
    """Filas de Macrotrends del tipo indicado."""
    if df is None or df.empty or "Datos" not in df.columns or statement not in MACROTRENDS_ITEMS:
        return pd.DataFrame()
    return df[df["Datos"].astype(str).isin(MACROTRENDS_ITEMS[statement])]


FILTERS = {"google": filter_google, "yahoo": filter_yahoo, "macrotrends": filter_macrotrends}


def split_by_statement(sources: dict[str, pd.DataFrame], statements=("balance", "cashflow", "income")
                       ) -> dict[str, dict[str, pd.DataFrame]]:
    """Aplica el filtro de cada fuente a cada tipo de estado.

    Devuelve ``{tipo: {fuente: DataFrame}}``; una fuente sin datos produce DataFrames vacíos.
    """
    result: dict[str, dict[str, pd.DataFrame]] = {}
    for statement in statements:
        result[statement] = {}
        for name, func in FILTERS.items():
            df = sources.get(name)
            result[statement][name] = func(df, statement) if df is not None and not df.empty else pd.DataFrame()
    return result
