"""Aplicación de escritorio (PyQt5)."""
from __future__ import annotations

import sys

from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import QApplication, QDialog, QMainWindow

from financial_scraper.config import ICON_PATH
from financial_scraper.logging_config import setup_logging
from financial_scraper.storage.equivalences_db import initialize_database
from financial_scraper.ui.views.ayuda_dialog import Ui_AyudaWindow
from financial_scraper.ui.views.equivalencias_dialog import EquivalenciasWindowUI
from financial_scraper.ui.views.main_window import Ui_MainWindow


class MainWindow(QMainWindow, Ui_MainWindow):
    """Ventana principal: une el layout de la vista con los diálogos auxiliares."""

    def __init__(self) -> None:
        super().__init__()
        self.setupUi(self)
        self.setWindowIcon(QIcon(str(ICON_PATH)))
        self.actionEquivalencias.triggered.connect(self.open_equivalencias_window)
        self.actionAcerca_de.triggered.connect(lambda: self.open_ayuda_window("acerca_de"))
        self.actionDocumentaci_n.triggered.connect(lambda: self.open_ayuda_window("documentacion"))
        self.actionSalir.triggered.connect(QApplication.quit)
        self.lineEdit.returnPressed.connect(self.on_search_clicked)
        self.showMaximized()

    def open_equivalencias_window(self) -> None:
        self.equivalencias_window = QDialog()
        self.equivalencias_ui = EquivalenciasWindowUI()
        self.equivalencias_ui.setupUi(self.equivalencias_window)
        self.equivalencias_window.exec_()

    def open_ayuda_window(self, tab_name: str) -> None:
        self.ayuda_window = QDialog()
        self.ayuda_ui = Ui_AyudaWindow()
        self.ayuda_ui.setupUi(self.ayuda_window, tab_name)
        self.ayuda_window.exec_()


def main() -> None:
    setup_logging()
    initialize_database()
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(ICON_PATH)))
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
