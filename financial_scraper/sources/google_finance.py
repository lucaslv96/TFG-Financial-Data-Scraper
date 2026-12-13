"""Google Finance: navegación con Selenium por la pestaña "Finanzas" y parseo de sus tablas."""
from __future__ import annotations

import re
from typing import Iterable, Optional

import pandas as pd
from bs4 import BeautifulSoup
from selenium.common.exceptions import TimeoutException, WebDriverException

from financial_scraper import config
from financial_scraper.fetching.browser import Browser
from financial_scraper.models.results import Source, SourceResult
from financial_scraper.sources.base import DataSource

_YEAR_RE = re.compile(r"^\d{4}$")
_EMPTY_VALUES = {"", "-", "—"}
_PREFIX_RE = r"^(Income_|Balance_|Cashflow_)"


# ---------------------------------------------------------------------------
# Parseo (funciones puras, sin navegador)
# ---------------------------------------------------------------------------

def parse_google_table(html: str, num_years: int = config.NUM_YEARS) -> pd.DataFrame:
    """Convierte el HTML de una tabla de la pestaña "Finanzas" en un DataFrame.

    La primera fila es la cabecera con los ejercicios (p.ej. 2022 … 2026). Devuelve
    los conceptos como índice y los ``num_years`` ejercicios más recientes como
    columnas, de más reciente a más antiguo. Las celdas sin dato ("-") quedan vacías
    y los conceptos sin ningún dato se descartan.
    """
    table = BeautifulSoup(html or "", "html.parser").find("table")
    if table is None:
        return pd.DataFrame()
    rows = table.find_all("tr")
    if not rows:
        return pd.DataFrame()

    header = [cell.get_text(" ", strip=True) for cell in rows[0].find_all(["th", "td"])]
    year_columns = [(i, text) for i, text in enumerate(header) if _YEAR_RE.match(text)]
    year_columns = sorted(year_columns, key=lambda c: c[1], reverse=True)[:num_years]
    if not year_columns:
        return pd.DataFrame()

    data: dict[str, dict[str, str]] = {}
    for row in rows[1:]:
        cells = row.find_all(["td", "th"])
        if len(cells) < 2:
            continue
        name = cells[0].get_text(" ", strip=True)
        if not name or name in data:
            continue
        values = {
            year: cells[i].get_text(strip=True)
            for i, year in year_columns
            if i < len(cells) and cells[i].get_text(strip=True) not in _EMPTY_VALUES
        }
        if values:
            data[name] = values

    if not data:
        return pd.DataFrame()
    df = pd.DataFrame.from_dict(data, orient="index")
    return df[[year for _, year in year_columns if year in df.columns]]


def combine_sections(sections: Iterable[tuple[str, pd.DataFrame]]) -> pd.DataFrame:
    """Une las secciones añadiendo a cada concepto el prefijo de su estado financiero.

    Si un concepto aparece en varias secciones (p.ej. "Ingresos netos" en la cuenta
    de resultados y en el flujo de caja) solo se conserva la primera aparición.
    """
    frames = []
    seen: set[str] = set()
    for prefix, df in sections:
        if df.empty:
            continue
        df = df[~df.index.duplicated(keep="first")]
        unique = df[~df.index.isin(seen)]
        if unique.empty:
            continue
        prefixed = unique.copy()
        prefixed.index = [prefix + str(name) for name in unique.index]
        frames.append(prefixed)
        seen.update(unique.index)

    if not frames:
        return pd.DataFrame()
    combined = pd.concat(frames, sort=False)
    years = sorted((c for c in combined.columns if _YEAR_RE.match(str(c))), reverse=True)
    return combined[years].dropna(how="all")


def strip_prefix(names: pd.Series) -> pd.Series:
    """Quita el prefijo Income_/Balance_/Cashflow_ de los conceptos."""
    return names.astype(str).str.replace(_PREFIX_RE, "", regex=True)


# ---------------------------------------------------------------------------
# Navegación
# ---------------------------------------------------------------------------

class GoogleFinanceSource(DataSource):
    source = Source.GOOGLE

    def __init__(self, exchanges: Iterable[str] = config.GOOGLE_EXCHANGES) -> None:
        super().__init__()
        self.exchanges = tuple(exchanges)

    def _fetch(self, ticker: str) -> SourceResult:
        with Browser() as browser:
            exchange = self._find_exchange(browser, ticker)
            if exchange is None:
                return SourceResult(self.source, ticker)
            self.logger.info("Google Finance: %s cotiza en %s.", ticker, exchange)
            self._select_annual_period(browser)
            sections = [(prefix, self._read_section(browser, name)) for prefix, name in config.GOOGLE_SECTIONS]
        return SourceResult(self.source, ticker, data=combine_sections(sections))

    def _find_exchange(self, browser: Browser, ticker: str) -> Optional[str]:
        """Prueba cada bolsa hasta que la pestaña Finanzas muestra una tabla."""
        cookies_checked = False
        for exchange in self.exchanges:
            browser.get(config.GOOGLE_FINANCE_URL.format(ticker=ticker, exchange=exchange))
            if not cookies_checked:
                browser.accept_cookies()
                cookies_checked = True
            if browser.try_wait_for_css(config.GOOGLE_TABLE_SELECTOR, config.SHORT_TIMEOUT):
                return exchange
        return None

    # La tabla se vuelve a renderizar al cambiar de pestaña, así que sus
    # propiedades se leen con JavaScript para evitar referencias obsoletas.
    _TABLE_JS = (
        "const t = document.querySelector(arguments[0]);"
        "if (!t) return null;"
        "if (arguments[1] === 'header') return [...t.querySelectorAll('thead th')].map(th => th.textContent.trim());"
        "if (arguments[1] === 'html') return t.outerHTML;"
        "return t.getAttribute(arguments[1]);"
    )

    def _table(self, browser: Browser, what: str):
        return browser.execute_script(self._TABLE_JS, config.GOOGLE_TABLE_SELECTOR, what)

    def _header_is_annual(self, browser: Browser) -> bool:
        return any(_YEAR_RE.match(h) for h in (self._table(browser, "header") or []))

    def _select_annual_period(self, browser: Browser) -> None:
        """Cambia la tabla de datos trimestrales (por defecto) a anuales."""
        button = browser.wait_for_css(config.GOOGLE_PERIOD_BUTTON_SELECTOR)
        browser.click(button)
        option = browser.wait_until(lambda _: next(
            (li for li in browser.find_all_css("li[role='menuitem']")
             if li.get_attribute("textContent").strip() == config.GOOGLE_ANNUAL_OPTION_TEXT),
            False,
        ))
        browser.click(option)
        browser.wait_until(lambda _: self._header_is_annual(browser))

    def _read_section(self, browser: Browser, section_name: str, attempts: int = 2) -> pd.DataFrame:
        """Pulsa la pestaña ``section_name`` y devuelve su tabla parseada."""
        for attempt in range(1, attempts + 1):
            try:
                current_label = self._table(browser, "aria-label")
                browser.click(browser.find_xpath(f"//button[normalize-space(.)='{section_name}']"))
                if current_label != section_name:
                    browser.wait_until(lambda _: self._table(browser, "aria-label") not in (None, current_label))
                browser.wait_until(lambda _: self._header_is_annual(browser))
                return parse_google_table(self._table(browser, "html"))
            except (TimeoutException, WebDriverException) as exc:
                self.logger.warning("Google Finance: intento %d leyendo '%s' falló: %s",
                                    attempt, section_name, str(exc).strip().splitlines()[0] if str(exc).strip() else exc)
        return pd.DataFrame()
