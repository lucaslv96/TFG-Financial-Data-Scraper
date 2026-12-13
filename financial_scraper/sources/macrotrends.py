"""Macrotrends: navegación con Selenium y parseo de sus tablas jqxGrid con BeautifulSoup.

Desde finales de 2026 Macrotrends muestra una verificación anti-bots de Cloudflare
que impide el acceso automatizado. La fuente la detecta y devuelve un aviso en
lugar de intentar saltársela.
"""
from __future__ import annotations

import re

import pandas as pd
from bs4 import BeautifulSoup
from selenium.common.exceptions import TimeoutException

from financial_scraper import config
from financial_scraper.fetching.browser import Browser
from financial_scraper.models.results import Source, SourceResult
from financial_scraper.sources.base import DataSource

CLOUDFLARE_WARNING = (
    "Macrotrends ha bloqueado el acceso automatizado con una verificación anti-bots "
    "de Cloudflare. No se pueden obtener sus datos; puede importar datos exportados "
    "previamente."
)

_YEAR_RE = re.compile(r"^(\d{4})")


# ---------------------------------------------------------------------------
# Parseo (funciones puras)
# ---------------------------------------------------------------------------

def normalize_columns(df: pd.DataFrame, num_years: int = config.NUM_YEARS) -> pd.DataFrame:
    """Deja la columna de conceptos como 'Datos' y las de año como 'AAAA'.

    Macrotrends usa como cabecera la fecha de cierre (p.ej. '2025-09-30'), de la
    más reciente a la más antigua. Se conservan los ``num_years`` ejercicios más
    recientes; las columnas sin año (vacías o de relleno) se descartan.
    """
    if df.empty or len(df.columns) == 0:
        return pd.DataFrame(columns=["Datos"])
    columns = list(df.columns)
    renames = {columns[0]: "Datos"}
    years: list[str] = []
    for col in columns[1:]:
        match = _YEAR_RE.match(str(col).strip())
        if match and match.group(1) not in years:
            renames[col] = match.group(1)
            years.append(match.group(1))
    years = sorted(years, reverse=True)[:num_years]
    df = df.loc[:, [c for c in columns if c in renames]].rename(columns=renames)
    df = df.loc[:, ~df.columns.duplicated()]
    return df[["Datos"] + years]


def parse_macrotrends_grid(html: str, num_years: int = config.NUM_YEARS) -> pd.DataFrame:
    """Extrae la tabla jqxGrid de una página de estados financieros de Macrotrends."""
    soup = BeautifulSoup(html or "", "html.parser")
    header_div = soup.find("div", id=config.MACROTRENDS_HEADERS_ID)
    grid = soup.find("div", id=config.MACROTRENDS_GRID_ID)
    if header_div is None or grid is None:
        return pd.DataFrame(columns=["Datos"])

    headers = [h.get_text(strip=True) for h in header_div.find_all("div", role="columnheader")]
    rows = [
        [cell.get_text(strip=True) for cell in row.find_all("div", class_="jqx-grid-cell")]
        for row in grid.find_all("div", role="row")
    ]
    rows = [r for r in rows if r and any(r)]
    if not headers or not rows:
        return pd.DataFrame(columns=["Datos"])

    width = len(headers)
    rows = [(r + [""] * width)[:width] for r in rows]
    return normalize_columns(pd.DataFrame(rows, columns=headers), num_years)


# ---------------------------------------------------------------------------
# Navegación
# ---------------------------------------------------------------------------

class MacrotrendsSource(DataSource):
    source = Source.MACROTRENDS

    def _fetch(self, ticker: str) -> SourceResult:
        base_url = config.MACROTRENDS_BASE_URL.format(ticker=ticker)
        with Browser() as browser:
            browser.get(base_url)
            # Macrotrends redirige a /stocks/charts/AAPL/apple/; esperar a eso o a Cloudflare
            try:
                browser.wait_until(
                    lambda _: browser.is_cloudflare_challenge() or (
                        "stocks/charts" in browser.current_url
                        and browser.current_url.rstrip("/").lower() != base_url.lower()
                    ),
                    timeout=config.MACROTRENDS_REDIRECT_TIMEOUT,
                )
            except TimeoutException:
                return SourceResult(self.source, ticker)
            if browser.is_cloudflare_challenge():
                self.logger.warning("Macrotrends: acceso bloqueado por Cloudflare para %s.", ticker)
                return SourceResult(self.source, ticker, warning=CLOUDFLARE_WARNING)

            company_url = browser.current_url.rstrip("/") + "/"
            frames = []
            for i, statement in enumerate(("income", "balance", "cashflow")):
                df = self._read_statement(browser, company_url + config.MACROTRENDS_PAGES[statement],
                                          accept_cookies=(i == 0))
                if df is None:
                    return SourceResult(self.source, ticker, warning=CLOUDFLARE_WARNING)
                if not df.empty:
                    frames.append(df)

        data = pd.concat(frames, axis=0).reset_index(drop=True) if frames else pd.DataFrame(columns=["Datos"])
        return SourceResult(self.source, ticker, data=data)

    def _read_statement(self, browser: Browser, url: str, accept_cookies: bool = False):
        """Devuelve la tabla de ``url``, un DataFrame vacío si no aparece o None si hay bloqueo."""
        browser.get(url)
        if browser.is_cloudflare_challenge():
            return None
        if accept_cookies:
            browser.accept_cookies(timeout=config.ELEMENT_TIMEOUT)
        if not browser.try_wait_for_css(f"#{config.MACROTRENDS_GRID_ID}", 15):
            self.logger.warning("Macrotrends: no apareció la tabla en %s.", url)
            return pd.DataFrame(columns=["Datos"])
        return parse_macrotrends_grid(browser.page_source)
