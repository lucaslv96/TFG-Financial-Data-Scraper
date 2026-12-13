"""Base de datos de equivalencias (sobre un archivo temporal)."""
import sqlite3

import pytest

from financial_scraper.models.field_catalog import DEFAULT_EQUIVALENCES
from financial_scraper.storage import equivalences_db as db


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "equivalencias.sqlite"
    db.initialize_database(path)
    return path


def test_default_equivalences_loaded(db_path):
    equivalences = db.load_equivalences(db_path)
    assert len(equivalences) == len(DEFAULT_EQUIVALENCES)
    revenue = next(e for e in equivalences if e.google_field == "Ingresos")
    assert revenue.statement == "income"
    assert revenue.yahoo_field == "Operating Revenue"
    assert revenue.macrotrends_field == "Revenue"


def test_initialize_is_idempotent(db_path):
    db.initialize_database(db_path)
    assert len(db.load_equivalences(db_path)) == len(DEFAULT_EQUIVALENCES)


def test_update_label_and_restore(db_path):
    row = next(r for r in db.editor_rows("income", db_path) if r[1] == "Ingresos")
    db.update_label("google", row[0], "Ventas", db_path)
    eq = next(e for e in db.load_equivalences(db_path) if e.google_field == "Ingresos")
    assert eq.google_label == "Ventas"

    db.restore_defaults(db_path)
    eq = next(e for e in db.load_equivalences(db_path) if e.google_field == "Ingresos")
    assert eq.google_label == "Ingresos"


def test_editor_rows_list_all_google_fields(db_path):
    rows = db.editor_rows("income", db_path)
    names = [r[1] for r in rows]
    assert "Ingresos" in names and "Gastos operativos" in names
    unmatched = next(r for r in rows if r[1] == "Gastos operativos")
    assert unmatched[3] == "" and unmatched[5] == ""


def test_old_database_is_rebuilt(tmp_path):
    path = tmp_path / "equivalencias.sqlite"
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE google_finance (id INTEGER PRIMARY KEY, tipo_dato TEXT)")
    conn.commit()
    conn.close()  # en Windows un archivo abierto no se puede renombrar
    db.initialize_database(path)
    assert len(db.load_equivalences(path)) == len(DEFAULT_EQUIVALENCES)
    assert (tmp_path / "equivalencias.sqlite.bak").exists()
