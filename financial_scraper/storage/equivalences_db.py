"""Base de datos SQLite de equivalencias entre los campos de las tres fuentes.

Esquema (sin cambios respecto a la versión original del TFG):

* ``google_finance``, ``yahoo_finance``, ``macrotrends``: un registro por campo con
  ``tipo_dato``, ``dato_inicial`` (nombre original) y ``dato_actual`` (nombre que se
  muestra y que el usuario puede editar).
* ``equivalencias``: une un campo de cada fuente que representan el mismo concepto.
"""
from __future__ import annotations

import logging
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Optional, Union

from financial_scraper import config
from financial_scraper.models.field_catalog import (
    DEFAULT_EQUIVALENCES, GOOGLE_ITEMS, MACROTRENDS_ITEMS, YAHOO_ITEMS,
)
from financial_scraper.processing.comparison import Equivalence

logger = logging.getLogger(__name__)

# Se incrementa cuando cambian los campos por defecto (p.ej. el rediseño de Google
# Finance de 2026): una base de datos de una versión anterior se regenera.
DB_VERSION = 2

SOURCE_TABLES = {"google": "google_finance", "yahoo": "yahoo_finance", "macrotrends": "macrotrends"}
_CATALOGS = {"google_finance": GOOGLE_ITEMS, "yahoo_finance": YAHOO_ITEMS, "macrotrends": MACROTRENDS_ITEMS}

PathLike = Union[str, Path]


def _db(path: Optional[PathLike]) -> Path:
    return Path(path) if path is not None else config.DB_PATH


def _connect(path: Optional[PathLike] = None) -> sqlite3.Connection:
    db_path = _db(path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# Inicialización
# ---------------------------------------------------------------------------

def initialize_database(path: Optional[PathLike] = None) -> None:
    """Crea la base de datos con los valores por defecto si no existe.

    No necesita conexión a internet. Si existe pero es de una versión anterior, se
    guarda una copia ``.bak`` y se vuelve a crear.
    """
    db_path = _db(path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        with closing(sqlite3.connect(db_path)) as conn:
            version = conn.execute("PRAGMA user_version").fetchone()[0]
        if version >= DB_VERSION:
            return
        backup = str(db_path) + ".bak"
        os.replace(db_path, backup)
        logger.warning("Base de datos de equivalencias desactualizada (v%s); copia guardada en %s.", version, backup)

    with closing(sqlite3.connect(db_path)) as conn:
        _create_tables(conn)
        _load_defaults(conn)
        conn.execute(f"PRAGMA user_version = {DB_VERSION}")
        conn.commit()
    logger.info("Base de datos de equivalencias creada en %s.", db_path)


def _create_tables(conn: sqlite3.Connection) -> None:
    for table in SOURCE_TABLES.values():
        conn.execute(f"""
            CREATE TABLE {table} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tipo_dato TEXT NOT NULL,
                dato_inicial TEXT NOT NULL,
                dato_actual TEXT NOT NULL
            )""")
    conn.execute("""
        CREATE TABLE equivalencias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tipo_dato TEXT NOT NULL,
            google_finance_id INTEGER,
            yahoo_finance_id INTEGER,
            macrotrends_id INTEGER,
            FOREIGN KEY (google_finance_id) REFERENCES google_finance(id),
            FOREIGN KEY (yahoo_finance_id)  REFERENCES yahoo_finance(id),
            FOREIGN KEY (macrotrends_id)    REFERENCES macrotrends(id)
        )""")


def _load_defaults(conn: sqlite3.Connection) -> None:
    ids: dict[tuple[str, str, str], int] = {}
    for table, catalog in _CATALOGS.items():
        for statement in ("income", "balance", "cashflow"):
            for name in dict.fromkeys(catalog[statement]):
                cur = conn.execute(
                    f"INSERT INTO {table} (tipo_dato, dato_inicial, dato_actual) VALUES (?, ?, ?)",
                    (statement, name, name),
                )
                ids[(table, statement, name)] = cur.lastrowid
    for statement, google, yahoo, macro in DEFAULT_EQUIVALENCES:
        conn.execute(
            "INSERT INTO equivalencias (tipo_dato, google_finance_id, yahoo_finance_id, macrotrends_id) "
            "VALUES (?, ?, ?, ?)",
            (statement, ids[("google_finance", statement, google)],
             ids[("yahoo_finance", statement, yahoo)], ids[("macrotrends", statement, macro)]),
        )


# ---------------------------------------------------------------------------
# Consultas
# ---------------------------------------------------------------------------

def load_equivalences(path: Optional[PathLike] = None) -> list[Equivalence]:
    """Equivalencias completas (con campo en las tres fuentes)."""
    query = """
        SELECT e.tipo_dato,
               g.dato_actual, g.dato_inicial,
               y.dato_actual, y.dato_inicial,
               m.dato_actual, m.dato_inicial
        FROM equivalencias e
        JOIN google_finance g ON e.google_finance_id = g.id
        JOIN yahoo_finance  y ON e.yahoo_finance_id  = y.id
        JOIN macrotrends    m ON e.macrotrends_id    = m.id
        WHERE g.dato_actual IS NOT NULL
        ORDER BY e.id"""
    with closing(_connect(path)) as conn:
        return [Equivalence(*row) for row in conn.execute(query)]


def editor_rows(statement: str, path: Optional[PathLike] = None) -> list[tuple]:
    """Filas para la ventana de equivalencias de un tipo de estado.

    Cada fila: (google_id, google, macro_id, macrotrends, yahoo_id, yahoo). Se listan
    todos los campos de Google aunque no tengan equivalencia.
    """
    query = """
        SELECT g.id, g.dato_actual,
               m.id, COALESCE(m.dato_actual, ''),
               y.id, COALESCE(y.dato_actual, '')
        FROM google_finance g
        LEFT JOIN equivalencias e ON g.id = e.google_finance_id
        LEFT JOIN macrotrends   m ON e.macrotrends_id   = m.id
        LEFT JOIN yahoo_finance y ON e.yahoo_finance_id = y.id
        WHERE g.tipo_dato = ? AND g.dato_actual IS NOT NULL
        ORDER BY g.id"""
    with closing(_connect(path)) as conn:
        return conn.execute(query, (statement,)).fetchall()


def update_label(source: str, row_id: int, value: str, path: Optional[PathLike] = None) -> None:
    """Cambia el nombre mostrado (``dato_actual``) de un campo de una fuente."""
    table = SOURCE_TABLES[source]
    with closing(_connect(path)) as conn:
        conn.execute(f"UPDATE {table} SET dato_actual = ? WHERE id = ?", (value, row_id))
        conn.commit()


def restore_defaults(path: Optional[PathLike] = None) -> None:
    """Restaura todos los nombres mostrados a su valor original."""
    with closing(_connect(path)) as conn:
        try:
            for table in SOURCE_TABLES.values():
                conn.execute(f"UPDATE {table} SET dato_actual = dato_inicial")
            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            raise RuntimeError(f"Error al restaurar valores por defecto: {exc}") from exc
