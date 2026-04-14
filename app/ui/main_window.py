from __future__ import annotations

from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QPushButton,
    QLabel,
    QStackedWidget,
    QStatusBar,
)
from PySide6.QtCore import Qt

from .pages import CreateBinaryPage, ReadBinaryPage


class MainWindow(QMainWindow):
    def __init__(self, profiles_dir: str) -> None:
        super().__init__()
        self.setWindowTitle("Binary R/W")
        self.resize(980, 720)

        self._stack = QStackedWidget()
        self.setCentralWidget(self._stack)

        self._menu_page = self._build_menu_page()
        self._create_page = CreateBinaryPage(profiles_dir, self.show_menu)
        self._read_page = ReadBinaryPage(profiles_dir, self.show_menu)

        self._stack.addWidget(self._menu_page)
        self._stack.addWidget(self._create_page)
        self._stack.addWidget(self._read_page)
        self._stack.setCurrentWidget(self._menu_page)
        self._build_statusbar()

    def _build_statusbar(self) -> None:
        status = QStatusBar(self)
        status.setSizeGripEnabled(False)
        signature = QLabel("Powered by Dedi Wibowo")
        signature.setStyleSheet("color: #666; margin-right: 14px;")
        status.addPermanentWidget(signature)
        self.setStatusBar(status)

    def _build_menu_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(16)

        title = QLabel("Binary R/W")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 28px; font-weight: 600;")

        subtitle = QLabel("ESP32 Binary Configuration Tool")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("color: #666;")

        btn_create = QPushButton("Create Binary File")
        btn_read = QPushButton("Read Binary File")
        for btn in (btn_create, btn_read):
            btn.setFixedWidth(260)
            btn.setMinimumHeight(44)

        btn_create.clicked.connect(lambda: self._stack.setCurrentWidget(self._create_page))
        btn_read.clicked.connect(lambda: self._stack.setCurrentWidget(self._read_page))

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(16)
        layout.addWidget(btn_create, alignment=Qt.AlignCenter)
        layout.addWidget(btn_read, alignment=Qt.AlignCenter)
        return page

    def show_menu(self) -> None:
        self._stack.setCurrentWidget(self._menu_page)
