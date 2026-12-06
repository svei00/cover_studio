"""Guardar copia anotada (`<nombre>_anotada.png`), duplicar con CTRL + D y TAB que pasa al siguiente campo."""
from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path

import pytest

from core.annotate import edit
from core.annotate.model import Icon, IconKind, Marker, Rect, Spotlight, StepBadge
from core.annotate.naming import annotated_name
from core.user_settings import load_last_copy_dir, save_last_copy_dir


@pytest.mark.parametrize("name, expected", [
    ("texto-final-correcto.png", "texto-final-correcto_anotada.png"),
    ("Fórmula  Última Versión.JPG", "Fórmula  Última Versión_anotada.png"),
    ("captura.v2.png", "captura.v2_anotada.png"),
    ("x_anotada.png", "x_anotada.png"),
    ("x_ANOTADA.webp", "x_ANOTADA.png"),
    ("x.original.png", "x_anotada.png"),
    ("x_anotada.original.png", "x_anotada.png"),
])
def test_nombre_de_la_copia(name, expected):
    folder = Path("D:/posts/2026_mi post")
    assert annotated_name(folder / name) == folder / expected


def test_recordar_la_carpeta(tmp_path):
    prefs = tmp_path / "annotate.json"
    assert load_last_copy_dir(prefs) is None
    save_last_copy_dir(tmp_path, prefs)
    assert load_last_copy_dir(prefs) == tmp_path
    prefs.write_text("{roto", encoding="utf-8")
    assert load_last_copy_dir(prefs) is None
    save_last_copy_dir(tmp_path / "ya-no-existe", prefs)
    assert load_last_copy_dir(prefs) is None


def test_duplicar_copia_con_sus_cambios_corrida_y_con_id_nuevo():
    icon = Icon("a1", (100.0, 100.0), IconKind.WARNING, size=40.0)
    copies = edit.duplicate_items([icon], [icon], 16.0)
    assert copies == [Icon("a2", (116.0, 116.0), IconKind.WARNING, size=40.0)]


def test_duplicar_un_paso_toma_el_numero_siguiente_y_el_foco_no_se_duplica():
    items = [StepBadge("a1", (50.0, 50.0), 1), StepBadge("a2", (90.0, 50.0), 2), Spotlight("a3", Rect(0, 0, 10, 10))]
    copies = edit.duplicate_items(items, items, 10.0)
    assert [(c.id, c.number) for c in copies] == [("a4", 3), ("a5", 4)]


def test_duplicar_un_marcador_lleva_su_flecha_propia():
    m = Marker("a1", Rect(10, 10, 50, 20), arrow_start=(100.0, 100.0), arrow_tip=(70.0, 20.0))
    (copy,) = edit.duplicate_items([m], [m], 10.0)
    assert copy.rect == Rect(20, 20, 50, 20) and copy.arrow_start == (110.0, 110.0) and copy.arrow_tip == (80.0, 30.0)


# --- interfaz --------------------------------------------------------------

pytest.importorskip("PySide6")

from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

import ui.annotate.tab as tab_module
from ui.annotate.context_menu import build_context_menu
from ui.annotate.controller import Tool
from ui.annotate.tab import AnnotateTab


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def env(qapp, tmp_path, monkeypatch):
    monkeypatch.setenv("COVER_STUDIO_HOME", str(tmp_path / "home"))
    monkeypatch.setattr(tab_module, "captures_dir", lambda: tmp_path / "pegadas")
    for folder in ("pegadas", "post"):
        (tmp_path / folder).mkdir()
    return tmp_path


def _open(path: Path) -> AnnotateTab:
    Image.new("RGB", (400, 300), (255, 255, 255)).save(path)
    t = AnnotateTab()
    t.show()
    t.load_capture(path)
    QApplication.processEvents()
    return t


def _add_marker(t):
    t.controller.set_style_scale(1.0)
    t.controller._commit_new(Marker("a1", Rect(100, 100, 120, 60)))


def test_guardar_copia_va_junto_a_la_captura_sin_tocar_el_original(env, monkeypatch):
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: pytest.fail("no debe preguntar"))
    original = env / "post" / "texto final.png"
    t = _open(original)
    before = original.read_bytes()
    _add_marker(t)
    messages = []
    t.statusMessage.connect(messages.append)
    assert t.save_annotated_copy()
    copy = env / "post" / "texto final_anotada.png"
    assert copy.exists() and original.read_bytes() == before
    assert (env / "post" / "texto final.anotar.json").exists()
    assert messages[-1].startswith("Guardado: texto final_anotada.png") and str(env / "post") in messages[-1]
    assert not t.is_dirty() and t.open_folder_btn.isVisible()
    first = copy.read_bytes()
    t.controller.delete_selected()
    assert t.save_annotated_copy() and copy.read_bytes() != first      # se reemplaza sin preguntar


def test_abrir_la_copia_anotada_no_la_sobrescribe(env, monkeypatch):
    warned = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: warned.append(a[1]))
    annotated = env / "post" / "x_anotada.png"
    t = _open(annotated)
    before = annotated.read_bytes()
    _add_marker(t)
    assert not t.save_annotated_copy()
    assert warned and annotated.read_bytes() == before


def test_una_captura_pegada_pregunta_una_vez_y_recuerda_la_carpeta(env, monkeypatch):
    asked = []

    def choose(parent, title, suggested, filters):
        asked.append(Path(suggested))
        return str(env / "post" / Path(suggested).name), filters

    monkeypatch.setattr(QFileDialog, "getSaveFileName", choose)
    t = _open(env / "pegadas" / "captura-1.png")
    assert t.save_annotated_copy() and t.save_annotated_copy()
    assert len(asked) == 1 and asked[0].name == "captura-1_anotada.png"
    assert (env / "post" / "captura-1_anotada.png").exists()
    other = _open(env / "pegadas" / "captura-2.png")
    assert other.save_annotated_copy()
    assert asked[-1] == env / "post" / "captura-2_anotada.png"          # propone la ultima carpeta


def test_cancelar_el_dialogo_no_guarda_nada(env, monkeypatch):
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: ("", ""))
    t = _open(env / "pegadas" / "c.png")
    assert not t.save_annotated_copy()
    assert list((env / "post").iterdir()) == [] and not (env / "pegadas" / "c.anotar.json").exists()


def test_atajos_ctrl_shift_s_y_ctrl_d(env):
    t = _open(env / "post" / "a.png")
    t.activateWindow()
    _add_marker(t)
    QTest.keyClick(t, Qt.Key_D, Qt.ControlModifier)
    assert len(t.doc.items) == 2 and t.controller.selected_id == t.doc.items[1].id
    t.controller.undo()
    assert len(t.doc.items) == 1
    QTest.keyClick(t, Qt.Key_S, Qt.ControlModifier | Qt.ShiftModifier)
    assert (env / "post" / "a_anotada.png").exists()


def test_el_menu_de_clic_derecho_duplica(env):
    t = _open(env / "post" / "a.png")
    t.controller.set_tool(Tool.SELECT)
    _add_marker(t)
    menu = build_context_menu(t.controller)
    next(a for a in menu.actions() if a.data() == "duplicate").trigger()
    assert len(t.doc.items) == 2


def test_tab_pasa_al_siguiente_campo_en_el_texto_de_anotar(env):
    t = _open(env / "post" / "a.png")
    from core.annotate.model import TextLabel
    t.controller._commit_new(TextLabel("a1", (20.0, 20.0), "hola"))
    box = t.panel._text_edit
    box.setFocus()
    QApplication.processEvents()
    QTest.keyClick(box, Qt.Key_Tab)
    assert "\t" not in box.toPlainText() and QApplication.focusWidget() is not box


def test_tab_en_el_titulo_de_portada_va_al_subtitulo(qapp, tmp_path, monkeypatch):
    monkeypatch.setenv("COVER_STUDIO_HOME", str(tmp_path))
    from ui.main_window import MainWindow
    w = MainWindow()
    w.show()
    w.activateWindow()
    w.title_edit.setFocus()
    QApplication.processEvents()
    QTest.keyClick(w.title_edit, Qt.Key_Tab)
    assert "\t" not in w.title_edit.toPlainText()
    assert QApplication.focusWidget() is w.subtitle_edit
