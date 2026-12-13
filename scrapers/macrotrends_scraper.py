import logging
import re
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.firefox.options import Options
from bs4 import BeautifulSoup


# Número de ejercicios anuales que se conservan (los más recientes)
NUM_ANIOS = 4

# Mensaje que se muestra al usuario cuando Cloudflare bloquea el acceso
AVISO_CLOUDFLARE = (
    "Macrotrends ha bloqueado el acceso automatizado con una verificación anti-bots "
    "de Cloudflare. No se pueden obtener sus datos; puede importar datos exportados "
    "previamente."
)

_MARCAS_CLOUDFLARE = (
    "just a moment", "un momento", "performing security verification",
    "verificación de seguridad", "verify you are human", "verifique que es un ser humano",
)

_ANIO_RE = re.compile(r"^(\d{4})")


def es_pagina_cloudflare(titulo, url, texto):
    """Indica si la página cargada es la verificación anti-bots de Cloudflare."""
    titulo = (titulo or "").lower()
    texto = (texto or "")[:2000].lower()
    return "__cf_chl" in (url or "") or any(m in titulo or m in texto for m in _MARCAS_CLOUDFLARE)


def _vacio():
    return pd.DataFrame(columns=["Datos"])


class MacrotrendsScraper:
    def __init__(self):
        self.options = Options()
        self.options.add_argument("--headless")
        self.options.add_argument("--window-size=1920,1080")
        self.driver = None
        self.button_accepted = False
        self.bloqueado = False  # True si Cloudflare bloqueó el acceso
        self.logger = logging.getLogger(__name__)

    # ------------------------------------------------------------------
    # Ciclo de vida del driver
    # ------------------------------------------------------------------

    def start_driver(self):
        if self.driver is None:
            try:
                self.driver = webdriver.Firefox(options=self.options)
            except Exception as e:
                self.logger.error("Error inicializando WebDriver: %s", e)
                self.driver = None

    def stop_driver(self):
        if self.driver:
            self.driver.quit()
            self.driver = None

    def close(self):
        self.stop_driver()

    # ------------------------------------------------------------------
    # Punto de entrada público
    # ------------------------------------------------------------------

    def get_financial_data(self, ticker):
        self.start_driver()
        if not self.driver:
            return _vacio()

        base_url = f"https://www.macrotrends.net/stocks/charts/{ticker}"
        try:
            self.driver.get(base_url)
            # Esperar a que la página redirija al nombre real de la empresa
            # (p.ej. /stocks/charts/AAPL/apple/) o a que aparezca Cloudflare
            WebDriverWait(self.driver, 15).until(
                lambda d: self._comprobar_cloudflare() or (
                    ticker.lower() in d.current_url.lower()
                    and "stocks/charts" in d.current_url
                    and d.current_url.rstrip('/').lower() != base_url.lower()
                )
            )
            if self.bloqueado:
                self.logger.warning("Macrotrends: acceso bloqueado por Cloudflare para %s.", ticker)
                self.stop_driver()
                return self._resultado_bloqueado()
            current_url = self.driver.current_url
            if not current_url.endswith('/'):
                current_url += '/'

            df_income  = self.extract_table_data(f"{current_url}income-statement")
            df_balance = self.extract_table_data(f"{current_url}balance-sheet")
            df_cashflow = self.extract_table_data(f"{current_url}cash-flow-statement")

            if df_income.empty and df_balance.empty and df_cashflow.empty:
                self.logger.warning("No se encontraron datos financieros para %s.", ticker)
                self.stop_driver()
                return self._resultado_bloqueado() if self.bloqueado else _vacio()

            frames = [df for df in [df_income, df_balance, df_cashflow] if not df.empty]
            combined = pd.concat(frames, axis=0).reset_index(drop=True)
            self.stop_driver()
            return combined

        except Exception as e:
            self.logger.error("Error al obtener datos de Macrotrends para %s: %s", ticker, e)
            self.stop_driver()
            return self._resultado_bloqueado() if self.bloqueado else _vacio()

    def _comprobar_cloudflare(self):
        try:
            texto = self.driver.find_element(By.TAG_NAME, "body").text
        except Exception:
            texto = ""
        if es_pagina_cloudflare(self.driver.title, self.driver.current_url, texto):
            self.bloqueado = True
        return self.bloqueado

    @staticmethod
    def _resultado_bloqueado():
        df = _vacio()
        df.attrs["aviso"] = AVISO_CLOUDFLARE
        return df

    # ------------------------------------------------------------------
    # Extracción de una tabla individual
    # ------------------------------------------------------------------

    def extract_table_data(self, url):
        self.start_driver()
        if not self.driver:
            return _vacio()

        self.driver.get(url)
        if self._comprobar_cloudflare():
            return _vacio()

        if not self.button_accepted:
            try:
                accept_button = WebDriverWait(self.driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Aceptar todo')]"))
                )
                accept_button.click()
                self.button_accepted = True
            except Exception:
                pass  # El diálogo no apareció; se continúa normalmente

        # Esperar a que la tabla de contenido esté presente en lugar de un sleep fijo
        try:
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.ID, "contentjqxgrid"))
            )
        except Exception:
            self.logger.warning("Tiempo de espera agotado para la tabla en %s.", url)
            return _vacio()

        soup = BeautifulSoup(self.driver.page_source, 'html.parser')

        column_headers_div = soup.find('div', id='columntablejqxgrid')
        if not column_headers_div:
            self.logger.warning("No se encontraron encabezados en %s.", url)
            return _vacio()

        dates = [h.text.strip() for h in column_headers_div.find_all('div', role='columnheader')]
        if not dates:
            return _vacio()

        table = soup.find('div', id='contentjqxgrid')
        if not table:
            return _vacio()

        rows = table.find_all('div', role='row')
        if not rows:
            return _vacio()

        data = [[col.text.strip() for col in row.find_all('div', class_='jqx-grid-cell')] for row in rows]
        df = pd.DataFrame(data, columns=dates)
        if df.empty:
            return _vacio()

        return self._normalizar_columnas(df)

    # ------------------------------------------------------------------
    # Helper: normaliza columnas al esquema estándar
    # ------------------------------------------------------------------

    @staticmethod
    def _normalizar_columnas(df):
        """Deja la columna de conceptos como 'Datos' y las columnas de año como 'AAAA'.

        Macrotrends usa como cabecera la fecha de cierre (p.ej. '2025-09-30'), de la
        más reciente a la más antigua. Se conservan los NUM_ANIOS ejercicios más
        recientes; las columnas sin año (vacías o de relleno) se descartan.
        """
        if df.empty or len(df.columns) == 0:
            return _vacio()

        columnas = list(df.columns)
        nuevas = {columnas[0]: "Datos"}
        anios = []
        for col in columnas[1:]:
            m = _ANIO_RE.match(str(col).strip())
            if m and m.group(1) not in anios:
                nuevas[col] = m.group(1)
                anios.append(m.group(1))
        anios = sorted(anios, reverse=True)[:NUM_ANIOS]
        df = df.loc[:, [c for c in columnas if c in nuevas]].rename(columns=nuevas)
        df = df.loc[:, ~df.columns.duplicated()]
        return df[["Datos"] + anios]
