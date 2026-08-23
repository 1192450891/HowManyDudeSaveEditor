"""暗色 Fusion 主题样式（QSS）。"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import QAbstractSpinBox, QSpinBox, QWidget

import config

DARK_QSS = """
QMainWindow, QWidget {
    background-color: #1e1e2e;
    color: #d0d0d8;
    font-size: 13px;
}
QTabWidget::pane {
    border: 1px solid #3a3a4a;
    border-radius: 4px;
    top: -1px;
}
QTabBar::tab {
    background: #2a2a3a;
    color: #b0b0b8;
    padding: 8px 18px;
    border: 1px solid #3a3a4a;
    border-bottom: none;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
    margin-right: 2px;
}
QTabBar::tab:selected {
    background: #3a3a50;
    color: #ffffff;
}
QTabBar::tab:hover:!selected {
    background: #32324a;
}
QTableWidget, QTableView {
    background-color: #26263a;
    alternate-background-color: #2c2c44;
    gridline-color: #3a3a4a;
    selection-background-color: #4a6cf7;
    selection-color: #ffffff;
    border: 1px solid #3a3a4a;
    border-radius: 4px;
}
QHeaderView::section {
    background-color: #303050;
    color: #d0d0e0;
    padding: 6px;
    border: 1px solid #3a3a4a;
    font-weight: bold;
}
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: #2c2c44;
    color: #e0e0e8;
    border: 1px solid #3f3f55;
    border-radius: 4px;
    padding: 5px 8px;
}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {
    border: 1px solid #4a6cf7;
}
/* SpinBox 上下按钮：高对比、易辨识 */
QSpinBox::up-button, QDoubleSpinBox::up-button,
QSpinBox::down-button, QDoubleSpinBox::down-button {
    subcontrol-origin: border;
    width: 20px;
    background-color: #45456a;
    border: 1px solid #5a5a7a;
}
QSpinBox::up-button, QDoubleSpinBox::up-button {
    subcontrol-position: top right;
    border-top-right-radius: 3px;
    border-bottom: none;
}
QSpinBox::down-button, QDoubleSpinBox::down-button {
    subcontrol-position: bottom right;
    border-bottom-right-radius: 3px;
    border-top: none;
}
QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover,
QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {
    background-color: #5b7af8;
    border-color: #6d8aff;
}
QComboBox::drop-down {
    border: none;
    width: 22px;
}
QComboBox QAbstractItemView,
QComboBox QListView {
    background-color: #2c2c44;
    color: #e0e0e8;
    selection-background-color: #4a6cf7;
    selection-color: #ffffff;
    border: 1px solid #3f3f55;
    outline: none;
}
QComboBox QAbstractItemView::item,
QComboBox QListView::item {
    min-height: 22px;
    padding: 2px 8px;
}
QComboBox QAbstractItemView::item:hover,
QComboBox QListView::item:hover {
    background-color: #3a3a55;
}
QPushButton {
    background-color: #3a3a55;
    color: #e0e0e8;
    border: 1px solid #4a4a66;
    border-radius: 5px;
    padding: 6px 16px;
}
QPushButton:hover {
    background-color: #45456a;
}
QPushButton:pressed {
    background-color: #2e2e48;
}
QPushButton:disabled {
    background-color: #2a2a3a;
    color: #666677;
}
QPushButton#primary {
    background-color: #4a6cf7;
    color: #ffffff;
    border: none;
    font-weight: bold;
}
QPushButton#primary:hover {
    background-color: #5b7af8;
}
QPushButton#danger {
    background-color: #b33a3a;
    color: #ffffff;
    border: none;
}
QPushButton#danger:hover {
    background-color: #c94a4a;
}
QGroupBox {
    border: 1px solid #3a3a4a;
    border-radius: 6px;
    margin-top: 12px;
    padding-top: 8px;
    font-weight: bold;
    color: #c0c0d0;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
}
QCheckBox {
    spacing: 6px;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid #4a4a66;
    border-radius: 3px;
    background: #2c2c44;
}
QCheckBox::indicator:checked {
    background: #4a6cf7;
    border: 1px solid #4a6cf7;
}
QLabel#title {
    font-size: 18px;
    font-weight: bold;
    color: #ffffff;
}
QLabel#subtitle {
    color: #8a8a9a;
}
QLabel#warning {
    color: #ff5252;
    font-weight: bold;
    font-size: 14px;
}
QLabel#empty {
    font-size: 16px;
    color: #8a8a9a;
    padding: 40px;
}
QStatusBar {
    background: #2a2a3a;
    color: #b0b0c0;
}
QMessageBox, QDialog {
    background-color: #24243a;
}
QScrollBar:vertical {
    background: #26263a;
    width: 12px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: #4a4a66;
    border-radius: 6px;
    min-height: 30px;
}
QScrollBar::handle:vertical:hover {
    background: #5a5a7a;
}
QScrollBar:horizontal {
    background: #26263a;
    height: 12px;
    margin: 0;
}
QScrollBar::handle:horizontal {
    background: #4a4a66;
    border-radius: 6px;
    min-width: 30px;
}
QScrollBar::add-line, QScrollBar::sub-line {
    width: 0;
    height: 0;
}
"""


def apply_theme(app) -> None:
    """给 QApplication 应用暗色主题。"""
    app.setStyle("Fusion")
    app.setStyleSheet(DARK_QSS)


class ArrowSpinBox(QSpinBox):
    """无增减按钮的数字框；滚轮不捕获（滚动穿透到父级），仅点击输入框修改。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setButtonSymbols(QAbstractSpinBox.NoButtons)

    def wheelEvent(self, event) -> None:
        event.ignore()


class BgPage(QWidget):
    """带背景图的页面基类（所有页签共用 res/Bg.png 作为背景）。

    用法：页面类改为继承 BgPage（而不是 QWidget）。
    """

    _bg_path = str(config.resource_path("res/Bg.png"))
    _bg_pixmap: QPixmap | None = None

    @classmethod
    def _ensure_bg(cls) -> None:
        if cls._bg_pixmap is None:
            pix = QPixmap(cls._bg_path)
            if not pix.isNull():
                cls._bg_pixmap = pix

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        BgPage._ensure_bg()
        if BgPage._bg_pixmap is not None:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            painter.drawPixmap(self.rect(), BgPage._bg_pixmap)
            painter.end()
