"""Navegador automatizado (Selenium + Firefox headless) para las fuentes con JavaScript.

Encapsula todo lo relacionado con la obtención de páginas: creación del driver,
tiempos de espera, reintentos, pausa mínima entre peticiones, aceptación del
diálogo de cookies y detección de la verificación anti-bots de Cloudflare.
"""
from __future__ import annotations

import logging
import time
from typing import Any, Callable, Optional

from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from financial_scraper import config
from financial_scraper.fetching.retry import retry

logger = logging.getLogger(__name__)


def is_cloudflare_page(title: Optional[str], url: Optional[str], text: Optional[str]) -> bool:
    """Indica si la página cargada es la verificación anti-bots de Cloudflare."""
    title = (title or "").lower()
    text = (text or "")[:2000].lower()
    if "__cf_chl" in (url or ""):
        return True
    return any(marker in title or marker in text for marker in config.CLOUDFLARE_MARKERS)


class Browser:
    """Firefox controlado por Selenium. Usar como gestor de contexto::

        with Browser() as browser:
            browser.get("https://...")
    """

    def __init__(
        self,
        headless: bool = config.BROWSER_HEADLESS,
        delay_between_requests: float = config.DELAY_BETWEEN_REQUESTS,
    ) -> None:
        self.headless = headless
        self.delay_between_requests = delay_between_requests
        self._driver: Optional[webdriver.Firefox] = None
        self._last_request = 0.0

    # ------------------------------------------------------------------
    # Ciclo de vida
    # ------------------------------------------------------------------
    def __enter__(self) -> "Browser":
        self.start()
        return self

    def __exit__(self, *exc_info: Any) -> None:
        self.quit()

    def start(self) -> None:
        if self._driver is not None:
            return
        options = Options()
        if self.headless:
            options.add_argument("--headless")
        width, height = config.BROWSER_WINDOW_SIZE.split(",")
        options.add_argument(f"--width={width}")
        options.add_argument(f"--height={height}")
        self._driver = webdriver.Firefox(options=options)
        self._driver.set_page_load_timeout(config.PAGE_LOAD_TIMEOUT)

    def quit(self) -> None:
        if self._driver is not None:
            try:
                self._driver.quit()
            except WebDriverException:
                pass
            self._driver = None

    @property
    def driver(self) -> webdriver.Firefox:
        if self._driver is None:
            raise RuntimeError("El navegador no está iniciado")
        return self._driver

    # ------------------------------------------------------------------
    # Navegación
    # ------------------------------------------------------------------
    def get(self, url: str) -> None:
        """Carga ``url`` respetando la pausa mínima entre peticiones y con reintentos."""
        def _load() -> None:
            elapsed = time.monotonic() - self._last_request
            if elapsed < self.delay_between_requests:
                time.sleep(self.delay_between_requests - elapsed)
            self._last_request = time.monotonic()
            logger.debug("GET %s", url)
            self.driver.get(url)

        retry(_load, exceptions=(TimeoutException, WebDriverException), description=f"Carga de {url}")

    @property
    def current_url(self) -> str:
        return self.driver.current_url

    @property
    def page_source(self) -> str:
        return self.driver.page_source

    def body_text(self) -> str:
        try:
            return self.driver.find_element(By.TAG_NAME, "body").text
        except WebDriverException:
            return ""

    def is_cloudflare_challenge(self) -> bool:
        return is_cloudflare_page(self.driver.title, self.driver.current_url, self.body_text())

    # ------------------------------------------------------------------
    # Esperas e interacción
    # ------------------------------------------------------------------
    def wait_until(self, condition: Callable[[webdriver.Firefox], Any], timeout: float = config.ELEMENT_TIMEOUT) -> Any:
        """Espera a que ``condition(driver)`` devuelva un valor verdadero (o lanza TimeoutException)."""
        return WebDriverWait(self.driver, timeout).until(condition)

    def wait_for_css(self, selector: str, timeout: float = config.ELEMENT_TIMEOUT) -> WebElement:
        return self.wait_until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)), timeout)

    def try_wait_for_css(self, selector: str, timeout: float = config.ELEMENT_TIMEOUT) -> bool:
        try:
            self.wait_for_css(selector, timeout)
            return True
        except TimeoutException:
            return False

    def find_xpath(self, xpath: str) -> WebElement:
        return self.driver.find_element(By.XPATH, xpath)

    def find_all_css(self, selector: str) -> list[WebElement]:
        return self.driver.find_elements(By.CSS_SELECTOR, selector)

    def click(self, element: WebElement) -> None:
        """Pulsa un elemento mediante JavaScript (más robusto ante capas superpuestas)."""
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'}); arguments[0].click();", element
        )

    def execute_script(self, script: str, *args: Any) -> Any:
        return self.driver.execute_script(script, *args)

    def accept_cookies(self, timeout: float = config.SHORT_TIMEOUT) -> bool:
        """Pulsa el botón de aceptar cookies si aparece. Devuelve True si lo pulsó."""
        conditions = " or ".join(f"contains(., '{text}')" for text in config.COOKIE_BUTTON_TEXTS)
        xpath = f"//button[.//text()[{conditions}]]"
        try:
            button = WebDriverWait(self.driver, timeout).until(EC.element_to_be_clickable((By.XPATH, xpath)))
            button.click()
            return True
        except (TimeoutException, WebDriverException):
            return False
