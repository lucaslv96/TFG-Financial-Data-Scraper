"""Conversión de los valores mostrados por cada fuente a números comparables.

* Google Finance (es): "478,83 mil M", "7.492,00 M", "17,46 %"
* Macrotrends: "$391,035" en millones de dólares
* Yahoo Finance: números (en unidades)
"""
from __future__ import annotations

import re
from typing import Any

import pandas as pd

_MACRO_THOUSANDS_RE = re.compile(r"^-?\d{1,3}(\.\d{3})+$")
_MACRO_COMMA_THOUSANDS_RE = re.compile(r"^-?\d{1,3}(,\d{3})+(\.\d+)?$")


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() in ("", "N/A", "nan", "-", "—")
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _parse_spanish_number(text: str) -> float:
    """'1.234,56' -> 1234.56 ; '-52,00' -> -52.0"""
    return float(text.replace(".", "").replace(",", "."))


def parse_google_value(value: Any) -> float:
    """Valor de Google Finance a número (en unidades). Devuelve 0.0 si no es interpretable."""
    if _is_missing(value):
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).replace("\xa0", " ").strip()
    multipliers = (("mil M", 1e9), ("M", 1e6), ("%", 1.0))
    try:
        for suffix, factor in multipliers:
            if text.endswith(suffix):
                return _parse_spanish_number(text[: -len(suffix)].strip()) * factor
        return _parse_spanish_number(text)
    except ValueError:
        return 0.0


def parse_macrotrends_value(value: Any) -> float:
    """Valor de Macrotrends (millones de USD) a número (en unidades)."""
    if _is_missing(value):
        return 0.0
    if isinstance(value, (int, float)):
        return float(value) * 1e6
    text = str(value).strip().replace("$", "")
    try:
        if _MACRO_COMMA_THOUSANDS_RE.match(text):
            # Formato inglés de Macrotrends: "$391,035" o "1,234.5" (coma = miles)
            clean = text.replace(",", "")
        elif "." in text and "," in text:
            clean = text.replace(".", "").replace(",", ".")
        elif "." in text:
            # "1.234" con grupos de 3 cifras es separador de miles; "1.5" es decimal
            clean = text.replace(".", "") if _MACRO_THOUSANDS_RE.match(text) else text
        else:
            clean = text.replace(",", ".")
        return float(clean) * 1e6
    except ValueError:
        return 0.0


def parse_yahoo_value(value: Any) -> float:
    """Valor de Yahoo Finance (ya numérico, o texto con comas de miles) a número."""
    if _is_missing(value):
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value).replace(",", ""))
    except ValueError:
        return 0.0


PARSERS = {"Google": parse_google_value, "Yahoo": parse_yahoo_value, "Macrotrends": parse_macrotrends_value}
