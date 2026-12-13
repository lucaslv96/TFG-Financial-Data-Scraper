"""Pestaña de datos equivalentes: tablas comparativas por tipo de estado,
filtro de años y apertura del gráfico al pulsar un grupo."""
from __future__ import annotations

import logging

import pandas as pd
from PyQt5 import QtGui, QtWidgets

from financial_scraper.processing.comparison import available_years, build_comparison_table
from financial_scraper.storage.equivalences_db import load_equivalences
from financial_scraper.ui.table_models import set_grouped_table

logger = logging.getLogger(__name__)

ALL_YEARS = "Todos los años"
GROUP_SIZE = 3            # una fila por fuente
GROUP_STRIDE = GROUP_SIZE + 1  # más la fila separadora

_COMBO_STYLE = """
    QComboBox {
        border: 1px solid #ccc;
        border-radius: 5px;
        padding: 5px;
        background-color: #f8f8f8;
    }
    QComboBox::drop-down {
        subcontrol-origin: padding;
        subcontrol-position: top right;
        width: 25px;
        border-left: 1px solid #ccc;
    }
    QComboBox:hover {
        background-color: #e0e0e0;
    }
    QComboBox QAbstractItemView {
        border: 1px solid #ccc;
        selection-background-color: #4a90d9;
    }
"""


def _tables(window) -> dict[str, QtWidgets.QTableView]:
    return {
        "balance": window.tableView_balance,
        "cashflow": window.tableView_cash_flow,
        "income": window.tableView_income_statement,
    }


def _has_data(window) -> bool:
    return any(not df.empty for per_source in getattr(window, "data_frames", {}).values()
               for df in per_source.values())


def _init_year_filter(window) -> None:
    """Crea el selector de años (solo la primera vez)."""
    window.year_filter_label = QtWidgets.QLabel("Filtrar años:", window.tab_2)
    font = QtGui.QFont()
    font.setPointSize(10)
    font.setBold(True)
    window.year_filter_label.setFont(font)

    combo = QtWidgets.QComboBox(window.tab_2)
    combo.setMinimumHeight(30)
    combo.setFont(QtGui.QFont("Arial", 10))
    combo.setStyleSheet(_COMBO_STYLE)
    combo.addItem(ALL_YEARS)
    combo.currentIndexChanged.connect(lambda: show_comparison(window))
    window.year_filter_combobox = combo

    frame = QtWidgets.QFrame(window.tab_2)
    frame.setFrameShape(QtWidgets.QFrame.StyledPanel)
    frame.setFrameShadow(QtWidgets.QFrame.Raised)
    frame.setStyleSheet("background-color: #f0f0f0; border-radius: 5px; padding: 5px;")
    layout = QtWidgets.QHBoxLayout(frame)
    layout.addWidget(window.year_filter_label)
    layout.addWidget(combo)
    layout.addStretch()
    layout.setContentsMargins(10, 5, 10, 5)
    window.year_filter_frame = frame

    index = window.tab_2_layout.indexOf(window.label_equivalentes)
    window.tab_2_layout.insertWidget(index + 1, frame)
    window.tab_2_layout.insertItem(
        index + 2, QtWidgets.QSpacerItem(20, 10, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Fixed)
    )

    for label in (window.label_equivalentes, window.label_balance,
                  window.label_cash_flow, window.label_income_statement):
        label_font = QtGui.QFont()
        label_font.setPointSize(11)
        label_font.setBold(True)
        label.setFont(label_font)
        label.setStyleSheet("color: #2c3e50; margin-top: 10px; margin-bottom: 5px;")


def _refresh_year_options(window) -> None:
    """Rellena el selector con los ejercicios cargados conservando la selección."""
    combo = window.year_filter_combobox
    years = available_years(window.data_frames)
    current = [combo.itemText(i) for i in range(1, combo.count())]
    if current == years:
        return
    selection = combo.currentText()
    combo.blockSignals(True)
    combo.clear()
    combo.addItems([ALL_YEARS, *years])
    combo.setCurrentIndex(max(combo.findText(selection), 0))
    combo.blockSignals(False)


def show_comparison(window) -> None:
    """(Re)construye las tres tablas de datos equivalentes."""
    if getattr(window, "year_filter_combobox", None) is None:
        _init_year_filter(window)
    if not hasattr(window, "data_frames"):
        window.data_frames = {}
    window.year_filter_frame.setVisible(_has_data(window))
    _refresh_year_options(window)

    selected = window.year_filter_combobox.currentText()
    years = available_years(window.data_frames) if selected == ALL_YEARS else [selected]
    equivalences = load_equivalences()

    window.comparison_tables = {}
    for statement, table_view in _tables(window).items():
        df = build_comparison_table(
            [eq for eq in equivalences if eq.statement == statement],
            window.data_frames.get(statement, {}),
            years,
        )
        window.comparison_tables[statement] = df
        set_grouped_table(table_view, df)
        try:
            table_view.clicked.disconnect()
        except TypeError:
            pass
        table_view.clicked.connect(lambda index, s=statement: open_group_chart(window, s, index))

    if not hasattr(window, "current_chart_window"):
        window.current_chart_window = None


def open_group_chart(window, statement: str, index) -> None:
    """Abre el gráfico del grupo (concepto) al que pertenece la celda pulsada."""
    df: pd.DataFrame = window.comparison_tables.get(statement, pd.DataFrame())
    start = (index.row() // GROUP_STRIDE) * GROUP_STRIDE
    if start + GROUP_SIZE - 1 >= df.shape[0]:
        return
    group = df.iloc[start:start + GROUP_SIZE].copy()
    title = group.iloc[0]["Datos"]

    if window.current_chart_window is not None:
        try:
            window.current_chart_window.close()
        except RuntimeError:
            pass  # Qt ya destruyó la ventana

    from financial_scraper.ui.controllers.chart_window import ChartWindow  # evita import circular
    window.current_chart_window = ChartWindow(group, title, window)
    window.current_chart_window.show()
