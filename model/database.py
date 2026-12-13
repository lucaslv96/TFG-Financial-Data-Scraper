import sqlite3
import os
import logging
from config import DB_PATH, DB_DIR
from model.data_manager import GOOGLE_ITEMS, YAHOO_ITEMS, MACROTRENDS_ITEMS

# Versión del esquema/datos por defecto. Se incrementa cuando cambian los nombres
# de los campos de las fuentes (p.ej. el rediseño de Google Finance de 2026), de
# forma que una base de datos antigua se regenera con los valores nuevos.
DB_VERSION = 2

# Equivalencias por defecto: (tipo, campo Google Finance, campo Yahoo Finance, campo Macrotrends)
EQUIVALENCIAS_POR_DEFECTO = [
    ('income',   'Ingresos',                             'Operating Revenue',                                 'Revenue'),
    ('income',   'EBITDA',                               'Normalized EBITDA',                                 'EBITDA'),
    ('balance',  'Efectivo e inversiones a corto plazo', 'Cash Cash Equivalents And Short Term Investments',  'Cash On Hand'),
    ('balance',  'Patrimonio total',                     'Stockholders Equity',                               'Share Holder Equity'),
    ('cashflow', 'Ingresos netos',                       'Net Income From Continuing Operations',             'Net Income/Loss'),
    ('cashflow', 'Flujo de efectivo de operaciones',     'Operating Cash Flow',                               'Cash Flow From Operating Activities'),
]


# ---------------------------------------------------------------------------
# Inicialización (se llama una sola vez al arrancar la app)
# ---------------------------------------------------------------------------

def initialize_database():
    """Crea el esquema y carga los datos por defecto si la BD no existe.

    No necesita conexión a internet: los campos de cada fuente están definidos
    en model/data_manager.py. Si la BD existe pero es de una versión anterior,
    se guarda una copia (.bak) y se regenera.
    """
    logger = logging.getLogger(__name__)
    db_filename = str(DB_PATH)
    os.makedirs(DB_DIR, exist_ok=True)

    if os.path.exists(db_filename):
        with sqlite3.connect(db_filename) as conn:
            version = conn.execute('PRAGMA user_version').fetchone()[0]
        if version >= DB_VERSION:
            return
        backup = db_filename + '.bak'
        os.replace(db_filename, backup)
        logger.warning("Base de datos de equivalencias desactualizada (v%s); copia guardada en %s.", version, backup)

    conn = sqlite3.connect(db_filename)
    try:
        cursor = conn.cursor()
        _create_tables(cursor)
        _load_default_data(cursor)
        cursor.execute(f'PRAGMA user_version = {DB_VERSION}')
        conn.commit()
    finally:
        conn.close()
    logger.info("Base de datos inicializada correctamente.")


def _create_tables(cursor):
    for tabla in ('google_finance', 'yahoo_finance', 'macrotrends'):
        cursor.execute(f'''
            CREATE TABLE {tabla} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tipo_dato TEXT NOT NULL,
                dato_inicial TEXT NOT NULL,
                dato_actual TEXT NOT NULL
            )
        ''')
    cursor.execute('''
        CREATE TABLE equivalencias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tipo_dato TEXT NOT NULL,
            google_finance_id INTEGER,
            yahoo_finance_id INTEGER,
            macrotrends_id INTEGER,
            FOREIGN KEY (google_finance_id) REFERENCES google_finance(id),
            FOREIGN KEY (yahoo_finance_id)  REFERENCES yahoo_finance(id),
            FOREIGN KEY (macrotrends_id)    REFERENCES macrotrends(id)
        )
    ''')


def _load_default_data(cursor):
    """Inserta los campos de cada fuente y las equivalencias por defecto (por nombre)."""
    ids = {}
    for tabla, items in (('google_finance', GOOGLE_ITEMS),
                         ('yahoo_finance', YAHOO_ITEMS),
                         ('macrotrends', MACROTRENDS_ITEMS)):
        for tipo in ('income', 'balance', 'cashflow'):
            for nombre in dict.fromkeys(items[tipo]):
                cursor.execute(
                    f'INSERT INTO {tabla} (tipo_dato, dato_inicial, dato_actual) VALUES (?, ?, ?)',
                    (tipo, nombre, nombre),
                )
                ids[(tabla, tipo, nombre)] = cursor.lastrowid

    for tipo, google, yahoo, macro in EQUIVALENCIAS_POR_DEFECTO:
        cursor.execute(
            'INSERT INTO equivalencias (tipo_dato, google_finance_id, yahoo_finance_id, macrotrends_id) '
            'VALUES (?, ?, ?, ?)',
            (tipo,
             ids[('google_finance', tipo, google)],
             ids[('yahoo_finance', tipo, yahoo)],
             ids[('macrotrends', tipo, macro)]),
        )


# ---------------------------------------------------------------------------
# DataManager — acceso a la BD en tiempo de ejecución
# ---------------------------------------------------------------------------

class DataManager:
    def __init__(self, db_filename=None):
        self.db_filename = db_filename or str(DB_PATH)
        self.conn = None
        self.cursor = None
        self.logger = logging.getLogger(__name__)
        self._connect()

    def _connect(self):
        if not os.path.exists(DB_DIR):
            os.makedirs(DB_DIR)
        self.conn = sqlite3.connect(self.db_filename)
        self.cursor = self.conn.cursor()

    def fetch_data(self, query):
        self.cursor.execute(query)
        return self.cursor.fetchall()

    def close(self):
        if self.conn:
            self.conn.close()
