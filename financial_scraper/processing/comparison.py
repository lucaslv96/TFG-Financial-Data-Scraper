"""Construcción de la tabla comparativa de datos equivalentes (lógica pura, sin Qt)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional, Sequence

import pandas as pd

from financial_scraper import config

NOT_AVAILABLE = "N/A"

# (etiqueta en la tabla, clave de la fuente en data_frames)
SOURCES = (("Google", "google"), ("Yahoo", "yahoo"), ("Macrotrends", "macrotrends"))


@dataclass(frozen=True)
class Equivalence:
    """Un concepto financiero equivalente en las tres fuentes.

    ``*_label`` es el nombre que se muestra (editable por el usuario) y
    ``*_field`` el nombre original del campo en la fuente, que es el que se busca
    en los datos.
    """
    statement: str
    google_label: str
    google_field: str
    yahoo_label: str
    yahoo_field: str
    macrotrends_label: str
    macrotrends_field: str

    def for_source(self, key: str) -> tuple[str, str]:
        return getattr(self, f"{key}_label"), getattr(self, f"{key}_field")


def is_year(column: object) -> bool:
    text = str(column)
    return len(text) == 4 and text.isdigit()


def available_years(data_frames: dict[str, dict[str, pd.DataFrame]], limit: int = config.NUM_YEARS) -> list[str]:
    """Ejercicios presentes en los datos cargados, de más reciente a más antiguo."""
    years: set[str] = set()
    for per_source in data_frames.values():
        for df in per_source.values():
            years.update(str(c) for c in df.columns if is_year(c))
    return sorted(years, reverse=True)[:limit]


def row_values(df: Optional[pd.DataFrame], field: str, years: Sequence[str]) -> Optional[list]:
    """Valores por año de la fila cuyo 'Datos' es ``field`` (None si no existe)."""
    if df is None or df.empty or "Datos" not in df.columns:
        return None
    match = df.loc[df["Datos"].astype(str) == str(field)]
    if match.empty:
        return None
    row = match.iloc[0]
    return [row[y] if y in row.index and not pd.isna(row[y]) else NOT_AVAILABLE for y in years]


def build_comparison_table(
    equivalences: Iterable[Equivalence],
    statement_frames: dict[str, pd.DataFrame],
    years: Sequence[str],
) -> pd.DataFrame:
    """Tabla con un grupo de tres filas (Google, Yahoo, Macrotrends) por equivalencia,
    separados por una fila vacía. Columnas: Fuente, Datos y un año por columna."""
    columns = ["Fuente", "Datos", *years]
    rows: list[list] = []
    for eq in equivalences:
        for label, key in SOURCES:
            display_name, field = eq.for_source(key)
            values = row_values(statement_frames.get(key), field, years) or [NOT_AVAILABLE] * len(years)
            rows.append([label, display_name, *values])
        rows.append([""] * len(columns))
    if rows:
        rows.pop()  # sin separador tras el último grupo
    return pd.DataFrame(rows, columns=columns)
