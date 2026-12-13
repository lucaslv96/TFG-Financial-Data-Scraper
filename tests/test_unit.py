"""
Tests unitarios que no requieren red, Firefox ni display.
Mockean selenium, yfinance y PyQt5 para probar solo la lógica pura.
"""
import sys
import pytest
import pandas as pd
from datetime import datetime
from unittest.mock import MagicMock

# --- Mockear dependencias pesadas ANTES de importar los módulos del proyecto ---
for _mod in [
    'selenium', 'selenium.webdriver', 'selenium.webdriver.common',
    'selenium.webdriver.common.by', 'selenium.webdriver.support',
    'selenium.webdriver.support.ui', 'selenium.webdriver.support.expected_conditions',
    'selenium.webdriver.firefox', 'selenium.webdriver.firefox.options',
    'yfinance',
    'PyQt5', 'PyQt5.QtCore', 'PyQt5.QtWidgets', 'PyQt5.QtGui',
    'matplotlib', 'matplotlib.backends', 'matplotlib.backends.backend_qt5agg',
    'matplotlib.figure',
]:
    sys.modules.setdefault(_mod, MagicMock())

from scrapers.macrotrends_scraper import MacrotrendsScraper, es_pagina_cloudflare  # noqa: E402
from scrapers.google_finance_scraper import parsear_tabla_finanzas, GoogleFinanceScraper  # noqa: E402
from scrapers.yahoo_finance_scraper import YahooFinanceScraper                # noqa: E402
from model.data_manager import (                                               # noqa: E402
    filtrar_datos_google, filtrar_datos_yahoo_importados,
    filtrar_datos_macrotrends, _YAHOO_BALANCE_ITEMS,
    _YAHOO_INCOME_ITEMS, _YAHOO_CASHFLOW_ITEMS,
)


# ===========================================================================
# config.py
# ===========================================================================

class TestConfig:
    def test_paths_are_absolute(self):
        from config import ROOT, DB_PATH, EXPORT_DIR, RESOURCES_DIR
        assert ROOT.is_absolute()
        assert DB_PATH.is_absolute()
        assert EXPORT_DIR.is_absolute()
        assert RESOURCES_DIR.is_absolute()

    def test_db_path_is_sqlite(self):
        from config import DB_PATH
        assert DB_PATH.suffix == '.sqlite'

    def test_export_dir_inside_data(self):
        from config import EXPORT_DIR
        assert 'data' in EXPORT_DIR.parts

    def test_db_path_inside_data(self):
        from config import DB_PATH
        assert 'data' in DB_PATH.parts


# ===========================================================================
# MacrotrendsScraper._normalizar_columnas
# ===========================================================================

class TestMacrotrendsNormalizar:
    def test_fechas_convertidas_a_anios(self):
        # Cabecera real de Macrotrends: concepto, columna vacía y fechas de cierre
        cols = ['Annual Data', '', '2026-09-30', '2025-09-30', '2024-09-30', '2023-09-30', '2022-09-30']
        df = pd.DataFrame([['Revenue', '', '5', '4', '3', '2', '1']], columns=cols)
        result = MacrotrendsScraper._normalizar_columnas(df)
        assert list(result.columns) == ['Datos', '2026', '2025', '2024', '2023']
        assert result.iloc[0]['2026'] == '5'

    def test_menos_de_cuatro_anios(self):
        df = pd.DataFrame([['Revenue', '1000']], columns=['Annual Data', '2025-12-31'])
        result = MacrotrendsScraper._normalizar_columnas(df)
        assert list(result.columns) == ['Datos', '2025']

    def test_df_vacio(self):
        assert list(MacrotrendsScraper._normalizar_columnas(pd.DataFrame()).columns) == ['Datos']


class TestCloudflare:
    def test_detecta_pagina_de_verificacion(self):
        assert es_pagina_cloudflare("Just a moment...", "https://www.macrotrends.net/x", "")
        assert es_pagina_cloudflare("Un momento…", "https://www.macrotrends.net/x", "")
        assert es_pagina_cloudflare("", "https://x/?__cf_chl_rt_tk=abc", "")

    def test_pagina_normal(self):
        assert not es_pagina_cloudflare("Apple Revenue 2010-2026 | AAPL",
                                        "https://www.macrotrends.net/stocks/charts/AAPL/apple/revenue",
                                        "Apple annual revenue")


# ===========================================================================
# YahooFinanceScraper._format_data
# ===========================================================================

class TestYahooFormatData:
    def _make_raw(self):
        """Simula el DataFrame crudo que devuelve yfinance."""
        cols = [
            datetime(2026, 9, 30),
            datetime(2025, 9, 30),
            datetime(2024, 9, 30),
            datetime(2023, 9, 30),
            datetime(2022, 9, 30),  # 5.ª columna — debe descartarse
        ]
        data = {c: [100, 200, 300] for c in cols}
        df = pd.DataFrame(data, index=['Total Revenue', 'Net Income', 'EBITDA'])
        return df

    def test_solo_cuatro_columnas(self):
        scraper = YahooFinanceScraper()
        result = scraper._format_data(self._make_raw())
        assert len(result.columns) == 5  # 'Datos' + 4 años

    def test_columna_datos_existe(self):
        scraper = YahooFinanceScraper()
        result = scraper._format_data(self._make_raw())
        assert 'Datos' in result.columns

    def test_columnas_son_años(self):
        scraper = YahooFinanceScraper()
        result = scraper._format_data(self._make_raw())
        year_cols = [c for c in result.columns if c != 'Datos']
        assert year_cols == ['2026', '2025', '2024', '2023']


# ===========================================================================
# filtrar_datos_yahoo_importados
# ===========================================================================

class TestFiltrarYahooImportados:
    def _make_yahoo_df(self):
        rows = (
            [{'Datos': item, '2024': 1, '2023': 2, '2022': 3, '2021': 4}
             for item in _YAHOO_BALANCE_ITEMS[:5]]
            + [{'Datos': item, '2024': 1, '2023': 2, '2022': 3, '2021': 4}
               for item in _YAHOO_INCOME_ITEMS[:5]]
            + [{'Datos': item, '2024': 1, '2023': 2, '2022': 3, '2021': 4}
               for item in _YAHOO_CASHFLOW_ITEMS[:5]]
        )
        return pd.DataFrame(rows)

    def test_filtro_balance_devuelve_solo_balance(self):
        df = self._make_yahoo_df()
        result = filtrar_datos_yahoo_importados(df, 'balance')
        assert not result.empty
        for val in result['Datos']:
            assert val in _YAHOO_BALANCE_ITEMS

    def test_filtro_income_devuelve_solo_income(self):
        df = self._make_yahoo_df()
        result = filtrar_datos_yahoo_importados(df, 'income')
        assert not result.empty
        for val in result['Datos']:
            assert val in _YAHOO_INCOME_ITEMS

    def test_filtro_tipo_invalido_devuelve_vacio(self):
        df = self._make_yahoo_df()
        result = filtrar_datos_yahoo_importados(df, 'inexistente')
        assert result.empty

    def test_df_vacio_devuelve_vacio(self):
        result = filtrar_datos_yahoo_importados(pd.DataFrame(), 'balance')
        assert result.empty


# ===========================================================================
# filtrar_datos_google
# ===========================================================================

class TestFiltrarGoogle:
    def _make_google_live_df(self):
        """Simula el DataFrame en vivo de GoogleFinanceScraper (índice = nombres)."""
        index = [
            'Income_Ingresos', 'Income_Gastos operativos', 'Income_Ingresos netos',
            'Balance_Efectivo e inversiones a corto plazo', 'Balance_Activos totales',
            'Cashflow_Flujo de efectivo de operaciones', 'Cashflow_Flujo de efectivo libre', 'Otro dato',
        ]
        return pd.DataFrame(
            {'2024': [1]*len(index), '2023': [2]*len(index),
             '2022': [3]*len(index), '2021': [4]*len(index)},
            index=index,
        )

    def test_income_contiene_ingresos(self):
        result = filtrar_datos_google(self._make_google_live_df(), 'income')
        assert not result.empty
        assert 'Datos' in result.columns
        assert 'Ingresos' in result['Datos'].values

    def test_balance_contiene_activos(self):
        result = filtrar_datos_google(self._make_google_live_df(), 'balance')
        assert not result.empty
        assert 'Activos totales' in result['Datos'].values

    def test_cashflow_contiene_flujo(self):
        result = filtrar_datos_google(self._make_google_live_df(), 'cashflow')
        assert not result.empty
        assert 'Flujo de efectivo libre' in result['Datos'].values
        # 'Ingresos netos' viene de la cuenta de resultados (prefijo Income_)
        assert 'Ingresos netos' in result['Datos'].values

    def test_df_vacio_devuelve_vacio(self):
        result = filtrar_datos_google(pd.DataFrame(), 'balance')
        assert result.empty

    def test_tipo_invalido_devuelve_vacio(self):
        result = filtrar_datos_google(self._make_google_live_df(), 'inexistente')
        assert result.empty


# ===========================================================================
# filtrar_datos_macrotrends
# ===========================================================================

class TestFiltrarMacrotrends:
    def _make_macro_df(self):
        items = ['Revenue', 'Net Income', 'Cash On Hand', 'Total Assets',
                 'Cash Flow From Operating Activities', 'Free Cash Flow', 'Dato raro']
        rows = [{'Datos': i, '2024': 1, '2023': 2, '2022': 3, '2021': 4} for i in items]
        return pd.DataFrame(rows)

    def test_income_devuelve_revenue(self):
        result = filtrar_datos_macrotrends(self._make_macro_df(), 'income')
        assert not result.empty
        assert 'Revenue' in result['Datos'].values

    def test_balance_devuelve_total_assets(self):
        result = filtrar_datos_macrotrends(self._make_macro_df(), 'balance')
        assert not result.empty
        assert 'Total Assets' in result['Datos'].values

    def test_cashflow_devuelve_operating(self):
        result = filtrar_datos_macrotrends(self._make_macro_df(), 'cashflow')
        assert not result.empty
        assert 'Cash Flow From Operating Activities' in result['Datos'].values

    def test_df_vacio_devuelve_vacio(self):
        result = filtrar_datos_macrotrends(pd.DataFrame(), 'balance')
        assert result.empty


# ===========================================================================
# GoogleFinanceScraper: parseo de la pestaña "Finanzas"
# ===========================================================================

_TABLA_GOOGLE = """
<table class="IvSrfb" aria-label="Balance de resultados">
 <thead><tr><th>Todos los valores en USD</th><th>2022</th><th>2023</th><th>2024</th><th>2025</th><th>2026</th></tr></thead>
 <tbody>
  <tr><td>Ingresos</td><td>394,33&nbsp;mil&nbsp;M</td><td>383,29&nbsp;mil&nbsp;M</td><td>391,04&nbsp;mil&nbsp;M</td><td>416,16&nbsp;mil&nbsp;M</td><td>478,83&nbsp;mil&nbsp;M</td></tr>
  <tr><td>Gastos por intereses</td><td>-</td><td>-</td><td>-</td><td>-</td><td>-</td></tr>
  <tr><td>Tipo impositivo efectivo</td><td>16,20 %</td><td>14,72 %</td><td>24,09 %</td><td>-</td><td>16,99 %</td></tr>
 </tbody>
</table>
"""


class TestParsearTablaGoogle:
    def test_cuatro_anios_mas_recientes_en_orden_descendente(self):
        df = parsear_tabla_finanzas(_TABLA_GOOGLE)
        assert list(df.columns) == ['2026', '2025', '2024', '2023']

    def test_valores(self):
        df = parsear_tabla_finanzas(_TABLA_GOOGLE)
        assert df.loc['Ingresos', '2026'] == '478,83\xa0mil\xa0M'
        assert pd.isna(df.loc['Tipo impositivo efectivo', '2025'])

    def test_filas_sin_datos_se_descartan(self):
        df = parsear_tabla_finanzas(_TABLA_GOOGLE)
        assert 'Gastos por intereses' not in df.index

    def test_html_sin_tabla(self):
        assert parsear_tabla_finanzas("<div>nada</div>").empty

    def test_combinar_prefija_y_evita_duplicados(self):
        income = pd.DataFrame({'2025': ['1', '2']}, index=['Ingresos', 'Ingresos netos'])
        cashflow = pd.DataFrame({'2025': ['2', '3']}, index=['Ingresos netos', 'Flujo de efectivo libre'])
        df = GoogleFinanceScraper()._combinar_dataframes(
            [('Income_', income), ('Balance_', pd.DataFrame()), ('Cashflow_', cashflow)])
        assert list(df.index) == ['Income_Ingresos', 'Income_Ingresos netos', 'Cashflow_Flujo de efectivo libre']


# ===========================================================================
# Base de datos de equivalencias
# ===========================================================================

class TestBaseDatos:
    def test_equivalencias_por_defecto_sin_red(self, tmp_path, monkeypatch):
        import sqlite3
        import model.database as database
        db = tmp_path / 'equivalencias.sqlite'
        monkeypatch.setattr(database, 'DB_PATH', db)
        monkeypatch.setattr(database, 'DB_DIR', tmp_path)
        database.initialize_database()
        with sqlite3.connect(db) as conn:
            filas = conn.execute(
                'SELECT e.tipo_dato, g.dato_inicial, y.dato_inicial, m.dato_inicial FROM equivalencias e '
                'JOIN google_finance g ON g.id = e.google_finance_id '
                'JOIN yahoo_finance y ON y.id = e.yahoo_finance_id '
                'JOIN macrotrends m ON m.id = e.macrotrends_id').fetchall()
        esperadas = [(t, g, y, m) for t, g, y, m in database.EQUIVALENCIAS_POR_DEFECTO]
        assert filas == esperadas

    def test_bd_antigua_se_regenera(self, tmp_path, monkeypatch):
        import sqlite3
        import model.database as database
        db = tmp_path / 'equivalencias.sqlite'
        sqlite3.connect(db).close()  # BD vacía, user_version = 0
        monkeypatch.setattr(database, 'DB_PATH', db)
        monkeypatch.setattr(database, 'DB_DIR', tmp_path)
        database.initialize_database()
        assert (tmp_path / 'equivalencias.sqlite.bak').exists()
        with sqlite3.connect(db) as conn:
            assert conn.execute('PRAGMA user_version').fetchone()[0] == database.DB_VERSION
