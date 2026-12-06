"""Selector de emojis: una rejilla con los utiles para anotar capturas y un cuadro para escribir o pegar cualquier otro (Win + . en
Windows abre el selector del sistema sobre ese cuadro). Se usa dentro de un menu emergente (boton Emoji y panel del sello)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QGridLayout, QLabel, QLineEdit, QToolButton, QVBoxLayout, QWidget

from core.annotate.emoji import CURATED, first_emoji

COLUMNS = 8
EMOJI_FAMILIES = ["Segoe UI Emoji", "Apple Color Emoji", "Noto Color Emoji"]


def emoji_font(point_size: int = 16) -> QFont:
    font = QFont()
    font.setFamilies(EMOJI_FAMILIES)
    font.setPointSize(point_size)
    return font


class EmojiPicker(QWidget):
    chosen = Signal(str)   # el emoji elegido (uno solo, con sus modificadores)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        column = QVBoxLayout(self)
        column.setContentsMargins(8, 8, 8, 8)
        self.buttons: dict[str, QToolButton] = {}
        for title, chars in CURATED.items():
            label = QLabel(title)
            label.setStyleSheet("color: gray;")
            column.addWidget(label)
            grid = QGridLayout()
            grid.setSpacing(2)
            for i, char in enumerate(chars):
                button = QToolButton()
                button.setText(char)
                button.setFont(emoji_font())
                button.setAutoRaise(True)
                button.setFixedSize(38, 38)
                button.setToolTip(char)
                button.clicked.connect(lambda _checked=False, c=char: self.chosen.emit(c))
                grid.addWidget(button, i // COLUMNS, i % COLUMNS)
                self.buttons[char] = button
            column.addLayout(grid)
        self.custom = QLineEdit()
        self.custom.setPlaceholderText("Otro: escribe o pega un emoji (Win + .) y Enter")
        self.custom.setFont(emoji_font(12))
        self.custom.returnPressed.connect(self._on_custom)
        column.addWidget(self.custom)

    def _on_custom(self) -> None:
        char = first_emoji(self.custom.text())
        if char:
            self.custom.clear()
            self.chosen.emit(char)
