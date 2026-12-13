"""Ventana de equivalencias: muestra y edita los nombres de los campos
equivalentes de cada fuente y permite restaurar los valores por defecto."""
from __future__ import annotations

import logging

from PyQt5 import QtGui
from PyQt5.QtWidgets import QMessageBox

from financial_scraper.storage import equivalences_db

logger = logging.getLogger(__name__)

# Orden de las columnas de la tabla del diálogo
COLUMNS = ("google", "yahoo", "macrotrends")
HEADERS = ["Google Finance", "Yahoo Finance", "Macrotrends"]


def populate_table(dialog, statement: str) -> None:
    """Carga en la tabla del diálogo las equivalencias de un tipo de estado."""
    rows = equivalences_db.editor_rows(statement)
    model = dialog.tableModel
    model.blockSignals(True)
    model.clear()
    model.setHorizontalHeaderLabels(HEADERS)
    dialog.row_ids = []
    for google_id, google, macro_id, macro, yahoo_id, yahoo in rows:
        model.appendRow([QtGui.QStandardItem(str(v)) for v in (google, yahoo, macro)])
        dialog.row_ids.append({"google": google_id, "yahoo": yahoo_id, "macrotrends": macro_id})
    for col in range(model.columnCount()):
        item = model.horizontalHeaderItem(col)
        if item:
            font = item.font()
            font.setBold(True)
            item.setFont(font)
    model.blockSignals(False)
    if hasattr(dialog, "tableView"):
        dialog.tableView.viewport().update()


def save_edited_item(dialog, item) -> None:
    """Guarda en la base de datos el nombre editado en una celda."""
    source = COLUMNS[item.column()]
    row_id = dialog.row_ids[item.row()][source]
    if row_id:
        equivalences_db.update_label(source, row_id, item.text())


def confirm_restore(dialog) -> None:
    """Pide confirmación y restaura los nombres por defecto."""
    message = ("⚠️ Esto restaurará los valores actuales a sus valores originales y "
               "perderás cualquier cambio realizado. ¿Quieres continuar?")
    answer = QMessageBox.question(None, "Confirmar Restauración", message,
                                  QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
    if answer != QMessageBox.Yes:
        return
    try:
        equivalences_db.restore_defaults()
    except RuntimeError as exc:
        QMessageBox.warning(None, "Error", str(exc))
        return
    QMessageBox.information(None, "Restauración", "Se han restaurado los valores por defecto.")
    populate_table(dialog, "balance")
