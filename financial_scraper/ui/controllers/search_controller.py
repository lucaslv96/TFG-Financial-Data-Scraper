"""Controlador de la ventana principal: búsqueda en paralelo, tablas por fuente,
búsqueda con ticker alternativo y exportación/importación."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Callable, Optional

import pandas as pd
from PyQt5 import QtCore, QtWidgets
from PyQt5.QtCore import QThread, pyqtSignal

from financial_scraper.models.results import Source, SourceResult
from financial_scraper.processing.filters import split_by_statement
from financial_scraper.sources.base import DataSource
from financial_scraper.sources.google_finance import GoogleFinanceSource
from financial_scraper.sources.macrotrends import MacrotrendsSource
from financial_scraper.sources.yahoo_finance import YahooFinanceSource
from financial_scraper.storage import exporters
from financial_scraper.ui.controllers.comparison_controller import show_comparison
from financial_scraper.ui.table_models import PandasModel, set_table_model

logger = logging.getLogger(__name__)

SOURCE_FACTORIES: dict[str, Callable[[], DataSource]] = {
    "google": GoogleFinanceSource,
    "yahoo": YahooFinanceSource,
    "macrotrends": MacrotrendsSource,
}

_DEFAULT_STATEMENT = "balance"

_ALT_BUTTON_STYLE = """
    background-color: #FF0000;
    color: white;
    font-weight: bold;
    border-radius: 3px;
    padding: 5px;
"""


class SourceWorker(QThread):
    """Consulta una fuente en segundo plano y emite su :class:`SourceResult`."""
    result = pyqtSignal(object)

    def __init__(self, source_key: str, ticker: str) -> None:
        super().__init__()
        self.source_key = source_key
        self.ticker = ticker

    def run(self) -> None:
        result = SOURCE_FACTORIES[self.source_key]().fetch(self.ticker)
        self.result.emit(result)


# ---------------------------------------------------------------------------
# Acceso a los widgets de cada fuente
# ---------------------------------------------------------------------------

def _source_widgets(window) -> dict[str, dict]:
    return {
        "google": {"table": window.tableView, "label": window.label_2, "search": window.search_google},
        "yahoo": {"table": window.tableView_3, "label": window.label_4, "search": window.search_yahoo},
        "macrotrends": {"table": window.tableView_4, "label": window.label_5, "search": window.search_macrotrends},
    }


def _empty_source_data() -> dict[str, pd.DataFrame]:
    return {key: pd.DataFrame() for key in SOURCE_FACTORIES}


def _ensure_state(window) -> None:
    if not hasattr(window, "source_data"):
        window.source_data = _empty_source_data()
        window.source_warnings = {}
        window.company_name = None
        window.current_statement = _DEFAULT_STATEMENT
        window.data_frames = split_by_statement(window.source_data)


# ---------------------------------------------------------------------------
# Búsqueda
# ---------------------------------------------------------------------------

def buscar_datos(window) -> None:
    """Lanza las tres búsquedas en paralelo para el ticker introducido."""
    ticker = window.lineEdit.text().strip().upper()
    if not ticker:
        return
    _ensure_state(window)

    window.statusLabel.setText("Estado: Buscando datos...")
    window.progressBar.setVisible(True)
    window.progressBar.setValue(0)
    hide_alternative_search(window)

    for widgets in _source_widgets(window).values():
        widgets["search"].setVisible(True)
        widgets["search"].setEnabled(True)
        widgets["table"].setModel(PandasModel())
    for table in (window.tableView_balance, window.tableView_cash_flow, window.tableView_income_statement):
        table.setModel(PandasModel())
    _reset_labels(window)
    if getattr(window, "year_filter_frame", None) is not None:
        window.year_filter_frame.setVisible(False)

    window.lineEdit.setEnabled(False)
    window.pushButton.setEnabled(False)
    for button in (window.balanceButton, window.flujoCajaButton, window.perdidasGananciasButton):
        button.setVisible(False)

    window.source_data = _empty_source_data()
    window.source_warnings = {}
    window.company_name = None
    window.finished_workers = 0
    window.workers = {}
    for key in SOURCE_FACTORIES:
        worker = SourceWorker(key, ticker)
        worker.result.connect(lambda result, w=window: _on_search_result(w, result))
        window.workers[key] = worker
        worker.start()


def _on_search_result(window, result: SourceResult) -> None:
    _store_result(window, result)
    window.finished_workers += 1
    total = len(SOURCE_FACTORIES)
    window.statusLabel.setText(f"{window.finished_workers}/{total} búsquedas completadas")
    window.progressBar.setValue(int(window.finished_workers / total * 100))
    if window.finished_workers == total:
        _on_search_finished(window)


def _store_result(window, result: SourceResult) -> None:
    key = result.source.value
    window.source_data[key] = result.data
    if result.warning:
        window.source_warnings[key] = result.warning
    else:
        window.source_warnings.pop(key, None)
    if result.company_name:
        window.company_name = result.company_name


def _on_search_finished(window) -> None:
    window.lineEdit.setEnabled(True)
    window.pushButton.setEnabled(True)
    show_alternative_search(window)
    _show_loaded_data(window)
    window.statusLabel.setText("Búsqueda completada")
    window.progressBar.setVisible(False)


def _show_loaded_data(window) -> None:
    """Filtra los datos cargados, muestra el balance y actualiza la comparativa."""
    window.data_frames = split_by_statement(window.source_data)
    window.current_statement = _DEFAULT_STATEMENT
    for button, statement in ((window.balanceButton, "balance"),
                              (window.flujoCajaButton, "cashflow"),
                              (window.perdidasGananciasButton, "income")):
        button.setVisible(True)
        try:
            button.clicked.disconnect()
        except TypeError:
            pass
        button.clicked.connect(lambda _=False, s=statement: show_statement(window, s))
    show_statement(window, _DEFAULT_STATEMENT)
    _update_labels(window)
    show_comparison(window)
    for widgets in _source_widgets(window).values():
        widgets["search"].setVisible(True)


def show_statement(window, statement: str) -> None:
    """Muestra en las tres tablas el tipo de estado indicado (balance/cashflow/income)."""
    window.current_statement = statement
    for key, widgets in _source_widgets(window).items():
        df = window.data_frames.get(statement, {}).get(key, pd.DataFrame())
        if not df.empty:
            set_table_model(widgets["table"], df)
        else:
            widgets["table"].setModel(PandasModel())


# ---------------------------------------------------------------------------
# Etiquetas
# ---------------------------------------------------------------------------

_BASE_LABELS = {
    "label_2": "Datos de Google Finance",
    "label_4": "Datos de Yahoo Finance",
    "label_5": "Datos de Macrotrends",
    "label_equivalentes": "Datos Equivalentes",
    "label_balance": "Datos de Balance",
    "label_cash_flow": "Datos de Flujo de Caja",
    "label_income_statement": "Cuenta de Pérdidas y Ganancias",
}


def _reset_labels(window) -> None:
    translate = QtCore.QCoreApplication.translate
    for attr, text in _BASE_LABELS.items():
        getattr(window, attr).setText(translate("MainWindow", text))


def _update_labels(window) -> None:
    """Añade el nombre de la empresa a las etiquetas de las fuentes con datos."""
    translate = QtCore.QCoreApplication.translate
    name = window.company_name
    label_attrs = {"google": "label_2", "yahoo": "label_4", "macrotrends": "label_5"}
    for key, attr in label_attrs.items():
        base = _BASE_LABELS[attr]
        has_data = not window.source_data[key].empty
        getattr(window, attr).setText(translate("MainWindow", f"{base} - {name}" if name and has_data else base))
    any_data = any(not df.empty for df in window.source_data.values())
    eq = _BASE_LABELS["label_equivalentes"]
    window.label_equivalentes.setText(translate("MainWindow", f"{eq} - {name}" if name and any_data else eq))


# ---------------------------------------------------------------------------
# Búsqueda con ticker alternativo (por fuente)
# ---------------------------------------------------------------------------

def show_alternative_search(window) -> None:
    """Muestra, para cada fuente sin datos, un campo para probar otro ticker."""
    for key, widgets in _source_widgets(window).items():
        label = getattr(window, f"{key}_alt_label", None)
        if not window.source_data[key].empty:
            if label is not None:
                _set_alt_visible(window, key, False)
            continue
        source = Source(key).label
        warning = window.source_warnings.get(key)
        text = (f"{warning} Puede intentarlo con otro ticker:" if warning
                else f"No se encontraron datos para {source}. Intente con otro ticker:")
        if label is None:
            _create_alt_widgets(window, key, widgets["table"])
        getattr(window, f"{key}_alt_label").setText(text)
        _set_alt_visible(window, key, True)


def hide_alternative_search(window) -> None:
    for key in SOURCE_FACTORIES:
        if getattr(window, f"{key}_alt_label", None) is not None:
            _set_alt_visible(window, key, False)
    window.tab.update()


def _create_alt_widgets(window, key: str, table_view) -> None:
    label = QtWidgets.QLabel("", window.tab)
    label.setStyleSheet("color: #FF0000; font-weight: bold;")
    edit = QtWidgets.QLineEdit(window.tab)
    edit.setStyleSheet("border: 1px solid #FF0000;")
    button = QtWidgets.QPushButton("Buscar", window.tab)
    button.setStyleSheet(_ALT_BUTTON_STYLE)
    button.clicked.connect(lambda: search_alternative(window, key, edit.text()))
    layout = QtWidgets.QHBoxLayout()
    for widget in (label, edit, button):
        layout.addWidget(widget)
    window.tabLayout.insertLayout(window.tabLayout.indexOf(table_view), layout)
    setattr(window, f"{key}_alt_label", label)
    setattr(window, f"{key}_alt_edit", edit)
    setattr(window, f"{key}_alt_button", button)


def _set_alt_visible(window, key: str, visible: bool) -> None:
    for suffix in ("label", "edit", "button"):
        getattr(window, f"{key}_alt_{suffix}").setVisible(visible)


def search_alternative(window, key: str, ticker: str) -> None:
    """Vuelve a consultar solo la fuente ``key`` con otro ticker."""
    ticker = ticker.strip().upper()
    if not ticker:
        return
    _ensure_state(window)
    source = Source(key).label
    window.statusLabel.setText(f"Buscando datos de {source}...")
    button = getattr(window, f"{key}_alt_button")
    button.setEnabled(False)
    button.setText("Buscando...")
    worker = SourceWorker(key, ticker)
    worker.result.connect(lambda result: _on_alternative_result(window, key, result))
    setattr(window, f"{key}_alt_worker", worker)
    worker.start()


def _on_alternative_result(window, key: str, result: SourceResult) -> None:
    button = getattr(window, f"{key}_alt_button")
    button.setEnabled(True)
    button.setText("Buscar")
    source = Source(key).label
    if result.data.empty:
        message = result.warning or f"No se encontraron datos para el ticker alternativo de {source}"
        window.statusLabel.setText(message)
        return
    _store_result(window, result)
    window.data_frames = split_by_statement(window.source_data)
    show_statement(window, window.current_statement)
    _set_alt_visible(window, key, False)
    _update_labels(window)
    show_comparison(window)
    window.statusLabel.setText(f"Datos de {source} actualizados")


# ---------------------------------------------------------------------------
# Exportación / importación
# ---------------------------------------------------------------------------

def exportar_datos(window) -> None:
    """Exporta los datos de la búsqueda actual a data/export/<TICKER>.xlsx y .sqlite."""
    _ensure_state(window)
    data = window.source_data
    if all(df.empty for df in data.values()):
        QtWidgets.QMessageBox.warning(None, "Exportar", "No hay datos para exportar.")
        return
    ticker = window.lineEdit.text().strip().upper() or "datos"
    args = (data["google"], data["yahoo"], data["macrotrends"], ticker)
    try:
        exporters.export_to_sqlite(*args)
        exporters.export_to_excel(*args)
    except Exception as exc:  # noqa: BLE001 - se informa al usuario
        logger.exception("Error al exportar")
        QtWidgets.QMessageBox.warning(None, "Exportar", f"Error al exportar datos: {exc}")
        return
    QtWidgets.QMessageBox.information(None, "Exportar", "Datos exportados exitosamente.")


def importar_datos(window) -> None:
    """Carga un .xlsx o .sqlite exportado y lo muestra como si fuera una búsqueda."""
    options = QtWidgets.QFileDialog.Options() | QtWidgets.QFileDialog.DontUseNativeDialog
    filename, _ = QtWidgets.QFileDialog.getOpenFileName(
        None, "Importar archivo", "", "Excel Files (*.xlsx);;SQLite Files (*.sqlite)", options=options,
    )
    if not filename:
        return
    try:
        frames = exporters.import_file(Path(filename))
    except ValueError as exc:
        QtWidgets.QMessageBox.warning(None, "Importar", f"Error al importar archivo: {exc}")
        return

    _ensure_state(window)
    window.source_data = {"google": frames.google, "yahoo": frames.yahoo, "macrotrends": frames.macrotrends}
    window.source_warnings = {}
    ticker = Path(filename).stem.upper()
    window.company_name = _company_name(ticker)
    window.finished_workers = len(SOURCE_FACTORIES)
    hide_alternative_search(window)
    _show_loaded_data(window)
    window.statusLabel.setText("Datos cargados con éxito")
    QtWidgets.QMessageBox.information(None, "Importar", "Datos importados exitosamente.")


def _company_name(ticker: str) -> Optional[str]:
    """Nombre de la empresa para un archivo importado (consulta Yahoo Finance)."""
    try:
        return YahooFinanceSource().get_company_name(ticker)
    except Exception:  # noqa: BLE001 - el nombre es opcional
        return None
