"""Configuración centralizada: rutas, URLs, tiempos de espera y parámetros de scraping.

Todo valor que pueda cambiar (porque cambie una web, una ruta o un límite) vive
aquí en lugar de estar repartido por el código.
"""
from __future__ import annotations

import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Rutas
# ---------------------------------------------------------------------------
if getattr(sys, "frozen", False):
    # Ejecutable generado con PyInstaller: los datos se guardan junto al .exe y
    # los recursos empaquetados se leen de la carpeta temporal de PyInstaller.
    ROOT_DIR = Path(sys.executable).resolve().parent
    BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", ROOT_DIR))
else:
    ROOT_DIR = Path(__file__).resolve().parent.parent
    BUNDLE_DIR = ROOT_DIR

DATA_DIR = ROOT_DIR / "data"
DB_DIR = DATA_DIR / "db"
DB_PATH = DB_DIR / "equivalencias.sqlite"
EXPORT_DIR = DATA_DIR / "export"

RESOURCES_DIR = BUNDLE_DIR / "resources"
ICON_PATH = RESOURCES_DIR / "icon.ico"

# ---------------------------------------------------------------------------
# Parámetros generales
# ---------------------------------------------------------------------------
# Número de ejercicios anuales (los más recientes) que se conservan por fuente
NUM_YEARS = 4

# Tipos de estado financiero que maneja la aplicación
STATEMENT_TYPES = ("balance", "cashflow", "income")

# ---------------------------------------------------------------------------
# Navegador (Selenium + Firefox) y peticiones
# ---------------------------------------------------------------------------
BROWSER_HEADLESS = True
BROWSER_WINDOW_SIZE = "1920,1080"
PAGE_LOAD_TIMEOUT = 30          # segundos máximos para cargar una página
ELEMENT_TIMEOUT = 10            # espera por defecto a que aparezca un elemento
SHORT_TIMEOUT = 5               # espera corta (p.ej. al probar cada bolsa)
DELAY_BETWEEN_REQUESTS = 1.0    # pausa mínima entre cargas de página (uso responsable)
RETRY_ATTEMPTS = 3              # intentos ante errores transitorios de red
RETRY_BASE_DELAY = 2.0          # espera inicial entre reintentos (se duplica en cada uno)

# Textos del botón de consentimiento de cookies (español / inglés)
COOKIE_BUTTON_TEXTS = ("Aceptar todo", "Accept all")

# ---------------------------------------------------------------------------
# Google Finance
# ---------------------------------------------------------------------------
GOOGLE_FINANCE_URL = "https://www.google.com/finance/quote/{ticker}:{exchange}?hl=es&tab=financials"
GOOGLE_TABLE_SELECTOR = "table.IvSrfb"
GOOGLE_PERIOD_BUTTON_SELECTOR = "button[aria-label^='Periodo seleccionado']"
GOOGLE_ANNUAL_OPTION_TEXT = "Anual"
# (prefijo que se añade a cada concepto, texto de la pestaña en Google Finance)
GOOGLE_SECTIONS = (
    ("Income_", "Balance de resultados"),
    ("Balance_", "Hoja de balance"),
    ("Cashflow_", "Flujo de efectivo"),
)
GOOGLE_EXCHANGES = (
    "NASDAQ", "NYSE", "AMEX", "OTCMKTS", "BME", "XMAD",
    "LON", "XLON", "XPAR", "Euronext", "ETR", "FWB",
    "MIL", "MIB", "XAMS", "SWX", "TSX", "BMV", "BVMF",
    "HKEX", "SEHK", "TSE", "ASX", "SGX", "BSE", "NSE", "SSE", "SZSE",
)

# ---------------------------------------------------------------------------
# Yahoo Finance (yfinance)
# ---------------------------------------------------------------------------
# Sufijos de mercado que se prueban si el ticker sin sufijo no devuelve datos
YAHOO_MARKET_SUFFIXES = (".MC", ".DE", ".L", ".PA", ".MI", ".AS", ".SW", ".TO", ".MX", ".HK", ".AX")

# ---------------------------------------------------------------------------
# Macrotrends
# ---------------------------------------------------------------------------
MACROTRENDS_BASE_URL = "https://www.macrotrends.net/stocks/charts/{ticker}"
MACROTRENDS_PAGES = {
    "income": "income-statement",
    "balance": "balance-sheet",
    "cashflow": "cash-flow-statement",
}
MACROTRENDS_GRID_ID = "contentjqxgrid"
MACROTRENDS_HEADERS_ID = "columntablejqxgrid"
MACROTRENDS_REDIRECT_TIMEOUT = 15

# Textos que identifican la página de verificación anti-bots de Cloudflare
CLOUDFLARE_MARKERS = (
    "just a moment", "un momento", "performing security verification",
    "verificación de seguridad", "verify you are human", "verifique que es un ser humano",
)
