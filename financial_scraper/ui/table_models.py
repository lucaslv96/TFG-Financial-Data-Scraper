"""Modelos y delegados Qt para mostrar DataFrames de pandas en QTableView."""
from __future__ import annotations

from typing import Optional

import pandas as pd
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtCore import QAbstractTableModel, Qt

# Cada grupo de la tabla comparativa: 3 filas (una por fuente) + 1 fila separadora
GROUP_SIZE = 4
ROWS_PER_GROUP = 3


def _display(value) -> str:
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return "N/A"
    except (TypeError, ValueError):
        pass
    return str(value)


class PandasModel(QAbstractTableModel):
    """Adaptador de solo lectura de un DataFrame a un modelo de tabla Qt."""

    def __init__(self, df: Optional[pd.DataFrame] = None, parent=None) -> None:
        super().__init__(parent)
        self._df = df if df is not None else pd.DataFrame()

    def rowCount(self, parent=None) -> int:  # noqa: N802 (API de Qt)
        return len(self._df.index)

    def columnCount(self, parent=None) -> int:  # noqa: N802
        return len(self._df.columns)

    def data(self, index, role=Qt.DisplayRole):
        if index.isValid() and role == Qt.DisplayRole:
            return _display(self._df.iloc[index.row(), index.column()])
        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):  # noqa: N802
        if orientation == Qt.Horizontal and role == Qt.DisplayRole and section < len(self._df.columns):
            return str(self._df.columns[section])
        return None


class GroupedPandasModel(PandasModel):
    """Modelo de la tabla comparativa: colorea alternativamente cada grupo de fuentes."""

    _COLORS = ("#F0F8FF", "#F0FFF0")

    def data(self, index, role=QtCore.Qt.DisplayRole):
        if not index.isValid():
            return None
        position = index.row() % GROUP_SIZE
        if position == ROWS_PER_GROUP and role == QtCore.Qt.DisplayRole:
            return ""  # fila separadora
        if role == QtCore.Qt.BackgroundRole and position < ROWS_PER_GROUP:
            group = index.row() // GROUP_SIZE
            return QtGui.QColor(self._COLORS[group % 2])
        return super().data(index, role)


class GroupFrameDelegate(QtWidgets.QStyledItemDelegate):
    """Dibuja un borde alrededor de cada grupo de tres filas."""

    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        row, col = index.row(), index.column()
        position = row % GROUP_SIZE
        if position >= ROWS_PER_GROUP:
            return
        pen = QtGui.QPen(QtGui.QColor("#2c3e50"))
        pen.setWidth(1)
        painter.setPen(pen)
        rect = option.rect
        if col == 0:
            painter.drawLine(rect.left(), rect.top(), rect.left(), rect.bottom())
        if col == index.model().columnCount() - 1:
            painter.drawLine(rect.right(), rect.top(), rect.right(), rect.bottom())
        if position == 0:
            painter.drawLine(rect.left(), rect.top(), rect.right(), rect.top())
        if position == ROWS_PER_GROUP - 1:
            painter.drawLine(rect.left(), rect.bottom(), rect.right(), rect.bottom())


def set_table_model(table_view: QtWidgets.QTableView, df: pd.DataFrame) -> None:
    """Muestra ``df`` en ``table_view`` con las columnas estiradas al ancho disponible."""
    table_view.setModel(PandasModel(df))
    table_view.resizeColumnsToContents()
    header = table_view.horizontalHeader()
    header.setStretchLastSection(True)
    header.setSectionResizeMode(QtWidgets.QHeaderView.Stretch)


def set_grouped_table(table_view: QtWidgets.QTableView, df: pd.DataFrame) -> None:
    """Muestra la tabla comparativa con colores y bordes por grupo."""
    table_view.setModel(GroupedPandasModel(df))
    table_view.resizeColumnsToContents()
    header = table_view.horizontalHeader()
    header.setStretchLastSection(True)
    header.setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
    table_view.setItemDelegate(GroupFrameDelegate(table_view))
