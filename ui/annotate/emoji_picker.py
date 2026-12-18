"""Selector de emojis: una rejilla con los utiles para anotar capturas y un cuadro para escribir o pegar cualquier otro (Win + . en
Windows abre el selector del sistema sobre ese cuadro). Vive en un dialogo flotante (no dentro de un QMenu: ese se cerraba al abrir
el panel de emojis de Windows y el emoji nunca llegaba al cuadro). Se usa desde el boton Emoji y el panel del sello."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QDialog, QGridLayout, QLabel, QLineEdit, QToolButton, QVBoxLayout, QWidget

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
        self.custom.textChanged.connect(self._on_custom_changed)
        self.custom.returnPressed.connect(self._on_custom)
        column.addWidget(self.custom)

    def _on_custom_changed(self, text: str) -> None:
        """Apenas llega un emoji al cuadro (lo escrito o lo que inserta Win + .), se elige sin esperar a Enter."""
        if self._on_custom():
            return

    def _on_custom(self) -> bool:
        char = first_emoji(self.custom.text())
        if not char:
            return False
        self.custom.clear()
        self.chosen.emit(char)
        return True


class EmojiPickerDialog(QDialog):
    """Dialogo flotante NO modal con el selector. No se cierra al perder el foco (el panel de emojis de Windows lo toma al abrirse):
    asi el emoji que se elige ahi se inserta en el cuadro y se aplica solo."""

    chosen = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Elegir emoji")
        self.setModal(False)
        self.setWindowFlag(Qt.Tool, True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.picker = EmojiPicker(self)
        layout.addWidget(self.picker)
        self.picker.chosen.connect(self._on_chosen)

    def _on_chosen(self, char: str) -> None:
        self.chosen.emit(char)
        self.close()

    def show_below(self, anchor: QWidget) -> None:
        """Lo muestra justo debajo de `anchor` (el boton que lo abrio), listo para escribir o para Win + ."""
        self.adjustSize()
        corner = anchor.mapToGlobal(QPoint(0, anchor.height()))
        self.move(corner)
        self.show()
        self.raise_()
        self.activateWindow()
        self.picker.custom.setFocus()
