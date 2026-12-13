import logging
import re
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.firefox.options import Options
from bs4 import BeautifulSoup
import pandas as pd


# Número de ejercicios anuales que se conservan (los más recientes)
NUM_ANIOS = 4

# Pestañas de la sección "Finanzas" de Google Finance y prefijo que se añade
# a cada fila para distinguir el estado financiero de origen.
SECCIONES = [
    ("Income_",   "Balance de resultados"),
    ("Balance_",  "Hoja de balance"),
    ("Cashflow_", "Flujo de efectivo"),
]

_VALORES_VACIOS = {"", "-", "—"}
_ANIO_RE = re.compile(r"^\d{4}$")


def parsear_tabla_finanzas(tabla_html, num_anios=NUM_ANIOS):
    """Convierte el HTML de una tabla de la pestaña "Finanzas" en un DataFrame.

    La tabla tiene una cabecera con los ejercicios (p.ej. 2022 … 2026) y una
    fila por concepto. Devuelve un DataFrame con los conceptos como índice y
    los ``num_anios`` ejercicios más recientes como columnas (de más reciente
    a más antiguo). Las celdas sin dato ("-") se dejan vacías.
    """
    soup = BeautifulSoup(tabla_html, "html.parser")
    tabla = soup.find("table")
    if tabla is None:
        return pd.DataFrame()

    filas = tabla.find_all("tr")
    if not filas:
        return pd.DataFrame()

    cabecera = [c.get_text(" ", strip=True) for c in filas[0].find_all(["th", "td"])]
    # Posición de cada columna de año en la fila
    columnas_anio = [(i, txt) for i, txt in enumerate(cabecera) if _ANIO_RE.match(txt)]
    if not columnas_anio:
        return pd.DataFrame()

    columnas_anio = sorted(columnas_anio, key=lambda x: x[1], reverse=True)[:num_anios]

    datos = {}
    for fila in filas[1:]:
        celdas = fila.find_all(["td", "th"])
        if len(celdas) < 2:
            continue
        nombre = celdas[0].get_text(" ", strip=True)
        if not nombre or nombre in datos:
            continue
        valores = {}
        for i, anio in columnas_anio:
            if i < len(celdas):
                valor = celdas[i].get_text(strip=True)
                if valor not in _VALORES_VACIOS:
                    valores[anio] = valor
        if valores:
            datos[nombre] = valores

    if not datos:
        return pd.DataFrame()

    df = pd.DataFrame.from_dict(datos, orient="index")
    anios = [anio for _, anio in columnas_anio if anio in df.columns]
    return df[anios]


class GoogleFinanceScraper:
    BASE_URL = "https://www.google.com/finance/quote/{ticker}:{exchange}?hl=es&tab=financials"
    TABLE_SELECTOR = "table.IvSrfb"
    PERIOD_BUTTON_SELECTOR = "button[aria-label^='Periodo seleccionado']"

    def __init__(self):
        self.options = Options()
        self.options.add_argument("--headless")
        self.options.add_argument("--window-size=1920,1080")
        self.exchanges = [
            'NASDAQ', 'NYSE', 'AMEX', 'OTCMKTS', 'BME', 'XMAD',
            'LON', 'XLON', 'XPAR', 'Euronext', 'ETR', 'FWB',
            'MIL', 'MIB', 'XAMS', 'SWX', 'TSX', 'BMV', 'BVMF',
            'HKEX', 'SEHK', 'TSE', 'ASX', 'SGX', 'BSE', 'NSE', 'SSE', 'SZSE',
        ]
        self.logger = logging.getLogger(__name__)

    # ------------------------------------------------------------------
    # Punto de entrada público
    # ------------------------------------------------------------------

    def get_stock_data(self, ticker):
        driver = webdriver.Firefox(options=self.options)
        try:
            exchange = self._find_exchange(driver, ticker)
            if not exchange:
                self.logger.warning("No se encontraron datos para %s en los exchanges disponibles.", ticker)
                return pd.DataFrame()

            self._seleccionar_periodo_anual(driver)

            secciones = []
            for prefijo, nombre in SECCIONES:
                secciones.append((prefijo, self._extraer_seccion(driver, nombre)))

            return self._combinar_dataframes(secciones)

        except Exception as e:
            self.logger.error("Error al procesar los datos de Google Finance: %s", e)
            return pd.DataFrame()
        finally:
            driver.quit()

    # ------------------------------------------------------------------
    # Detección del exchange (usa Selenium para que se ejecute el JS)
    # ------------------------------------------------------------------

    def _find_exchange(self, driver, ticker):
        """Prueba cada exchange hasta encontrar la tabla de la pestaña Finanzas."""
        cookies_accepted = False
        for exchange in self.exchanges:
            driver.get(self.BASE_URL.format(ticker=ticker, exchange=exchange))
            if not cookies_accepted:
                self._aceptar_cookies(driver)
                cookies_accepted = True
            try:
                WebDriverWait(driver, 5).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, self.TABLE_SELECTOR))
                )
                return exchange
            except Exception:
                continue
        return None

    # ------------------------------------------------------------------
    # Helpers de navegación y extracción
    # ------------------------------------------------------------------

    def _aceptar_cookies(self, driver):
        """Acepta el diálogo de consentimiento de Google si aparece (ES o EN)."""
        try:
            boton = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((
                    By.XPATH,
                    "//button[.//text()[contains(., 'Aceptar todo') or contains(., 'Accept all')]]",
                ))
            )
            boton.click()
        except Exception:
            pass  # El diálogo no apareció; se continúa normalmente

    def _click_js(self, driver, elemento):
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'}); arguments[0].click();", elemento)

    def _seleccionar_periodo_anual(self, driver):
        """Cambia la tabla de datos trimestrales (por defecto) a anuales."""
        boton = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, self.PERIOD_BUTTON_SELECTOR))
        )
        self._click_js(driver, boton)
        opcion = WebDriverWait(driver, 10).until(
            lambda d: next(
                (li for li in d.find_elements(By.CSS_SELECTOR, "li[role='menuitem']")
                 if li.get_attribute("textContent").strip() == "Anual"),
                False,
            )
        )
        self._click_js(driver, opcion)
        # Esperar a que la cabecera muestre años (p.ej. "2025") en lugar de trimestres
        WebDriverWait(driver, 10).until(lambda d: self._cabecera_es_anual(d))

    def _tabla_js(self, driver, propiedad):
        """Lee una propiedad de la tabla actual con JS (evita referencias obsoletas,
        ya que Google Finance vuelve a renderizar la tabla al cambiar de pestaña)."""
        return driver.execute_script(
            "const t = document.querySelector(arguments[0]);"
            "if (!t) return null;"
            "if (arguments[1] === 'cabecera') return [...t.querySelectorAll('thead th')].map(th => th.textContent.trim());"
            "return t.getAttribute(arguments[1]) || (arguments[1] === 'outerHTML' ? t.outerHTML : null);",
            self.TABLE_SELECTOR, propiedad,
        )

    def _cabecera_es_anual(self, driver):
        cabeceras = self._tabla_js(driver, "cabecera") or []
        return any(_ANIO_RE.match(c) for c in cabeceras)

    def _extraer_seccion(self, driver, nombre_seccion, intentos=2):
        """Pulsa la pestaña indicada y devuelve su tabla como DataFrame."""
        for intento in range(1, intentos + 1):
            try:
                etiqueta_actual = self._tabla_js(driver, "aria-label")
                boton = driver.find_element(By.XPATH, f"//button[normalize-space(.)='{nombre_seccion}']")
                self._click_js(driver, boton)
                if etiqueta_actual != nombre_seccion:
                    # La tabla se sustituye: esperar a que cambie su aria-label
                    WebDriverWait(driver, 10).until(
                        lambda d: self._tabla_js(d, "aria-label") not in (None, etiqueta_actual)
                    )
                WebDriverWait(driver, 10).until(lambda d: self._cabecera_es_anual(d))
                return parsear_tabla_finanzas(self._tabla_js(driver, "outerHTML"))
            except Exception as e:
                self.logger.warning("Intento %d: error extrayendo la sección '%s' de Google Finance: %s",
                                    intento, nombre_seccion, str(e).splitlines()[0] if str(e) else e)
        return pd.DataFrame()

    # ------------------------------------------------------------------
    # Combinación de secciones
    # ------------------------------------------------------------------

    def _combinar_dataframes(self, secciones):
        """Concatena las secciones añadiendo el prefijo de origen a cada fila.

        Si un concepto aparece en varias secciones (p.ej. "Ingresos netos" en la
        cuenta de resultados y en el flujo de caja) solo se conserva la primera
        aparición, igual que hacía la versión original.
        """
        dataframes = []
        seen_names = set()

        for prefix, df in secciones:
            if df.empty:
                continue
            df = df[~df.index.duplicated(keep='first')]
            unique = df[~df.index.isin(seen_names)]
            if not unique.empty:
                prefixed = unique.copy()
                prefixed.index = [prefix + str(idx) for idx in unique.index]
                dataframes.append(prefixed)
                seen_names.update(unique.index)

        if not dataframes:
            return pd.DataFrame()

        combined = pd.concat(dataframes, sort=False)
        anios = sorted([c for c in combined.columns if _ANIO_RE.match(str(c))], reverse=True)
        combined = combined[anios]
        combined = combined[~combined.index.duplicated(keep='first')]
        combined = combined.dropna(how='all')
        return combined
