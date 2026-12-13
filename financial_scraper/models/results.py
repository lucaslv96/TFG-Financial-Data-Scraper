"""Modelos de datos compartidos por las fuentes, el procesado y la interfaz."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

import pandas as pd


class StatementType(str, Enum):
    """Tipo de estado financiero."""
    BALANCE = "balance"
    INCOME = "income"
    CASHFLOW = "cashflow"


class Source(str, Enum):
    """Fuentes de datos soportadas."""
    GOOGLE = "google"
    YAHOO = "yahoo"
    MACROTRENDS = "macrotrends"

    @property
    def label(self) -> str:
        return {"google": "Google Finance", "yahoo": "Yahoo Finance", "macrotrends": "Macrotrends"}[self.value]


@dataclass
class SourceResult:
    """Resultado de consultar una fuente para un ticker.

    ``data`` sigue el formato de cada fuente:

    * Google Finance: conceptos en el índice con prefijo ``Income_``/``Balance_``/``Cashflow_``
      y una columna por ejercicio ('2026', '2025', …).
    * Yahoo Finance y Macrotrends: columna ``Datos`` con el concepto y una columna por ejercicio.

    ``warning`` contiene un mensaje para el usuario cuando la fuente no pudo
    consultarse por un motivo conocido (p.ej. un bloqueo anti-bots).
    """
    source: Source
    ticker: str
    data: pd.DataFrame = field(default_factory=pd.DataFrame)
    warning: Optional[str] = None
    company_name: Optional[str] = None

    @property
    def ok(self) -> bool:
        return not self.data.empty
