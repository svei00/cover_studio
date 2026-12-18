import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication


@pytest.fixture
def qapp():
    return QApplication.instance() or QApplication([])


def _window(qapp, tmp_path, monkeypatch):
    monkeypatch.setenv("COVER_STUDIO_HOME", str(tmp_path))
    from ui.main_window import MainWindow

    w = MainWindow()
    w.show()
    w.activateWindow()
    return w


def test_home_y_ctrl_inicio_van_al_principio_del_subtitulo(qapp, tmp_path, monkeypatch):
    w = _window(qapp, tmp_path, monkeypatch)
    w.subtitle_edit.setText("Guia rapida para contadores")
    w.subtitle_edit.setFocus()
    w.subtitle_edit.setCursorPosition(10)
    QTest.keyClick(w.subtitle_edit, Qt.Key_Home)
    assert w.subtitle_edit.cursorPosition() == 0
    w.subtitle_edit.setCursorPosition(10)
    QTest.keyClick(w.subtitle_edit, Qt.Key_Home, Qt.ControlModifier)
    assert w.subtitle_edit.cursorPosition() == 0


def test_home_y_ctrl_inicio_van_al_principio_del_titulo(qapp, tmp_path, monkeypatch):
    w = _window(qapp, tmp_path, monkeypatch)
    w.title_edit.setPlainText("Primera linea del titulo\nSegunda linea del titulo")
    w.title_edit.setFocus()
    QApplication.processEvents()
    cursor = w.title_edit.textCursor()
    cursor.setPosition(len(w.title_edit.toPlainText()))
    w.title_edit.setTextCursor(cursor)
    QTest.keyClick(w.title_edit, Qt.Key_Home)
    assert w.title_edit.textCursor().position() == 0
    cursor = w.title_edit.textCursor()
    cursor.setPosition(len(w.title_edit.toPlainText()))
    w.title_edit.setTextCursor(cursor)
    QTest.keyClick(w.title_edit, Qt.Key_Home, Qt.ControlModifier)
    assert w.title_edit.textCursor().position() == 0
