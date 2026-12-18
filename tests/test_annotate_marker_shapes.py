import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path

import pytest

from core.annotate import edit
from core.annotate.io import item_from_dict, item_to_dict
from core.annotate.model import (
    AnnotationDoc,
    ArrowBody,
    ArrowSide,
    Marker,
    MarkerShape,
    Rect,
)
from core.annotate.primitives import (
    PCircle,
    PLine,
    PPolyline,
    PRect,
    marker_arrow,
    marker_primitives,
)
from core.annotate.style import DYNAMIC_ARROW_WIDTH, DYNAMIC_HEAD_SIZE, GLOW_GOLD, MARKER_STROKE, RED

RECT = Rect(100, 100, 200, 80)
CENTER = (200.0, 140.0)


def _doc(*items, size=(800, 500)):
    return AnnotationDoc(Path("x.png"), size, list(items), style_scale=1.0)


# --- modelo y archivo ------------------------------------------------------

def test_el_rectangulo_es_la_forma_de_fabrica():
    assert Marker("m", RECT).shape is MarkerShape.RECT


def test_la_forma_se_guarda_y_se_recupera():
    for shape in MarkerShape:
        m = Marker("m", RECT, ArrowSide.NONE, shape=shape)
        assert item_from_dict(item_to_dict(m)) == m


def test_un_proyecto_viejo_o_con_forma_invalida_abre_rectangulo():
    data = item_to_dict(Marker("m", RECT, ArrowSide.NONE))
    del data["shape"]
    assert item_from_dict(data).shape is MarkerShape.RECT
    data["shape"] = "triangulo"
    assert item_from_dict(data).shape is MarkerShape.RECT


# --- dibujo ----------------------------------------------------------------

def test_el_circulo_se_inscribe_centrado_en_el_rectangulo():
    m = Marker("m", RECT, ArrowSide.NONE, shape=MarkerShape.CIRCLE)
    prims = marker_primitives(m, 1.0, ArrowSide.NONE)
    main = [p for p in prims if isinstance(p, PCircle) and p.stroke == RED]
    glow = [p for p in prims if isinstance(p, PCircle) and p.stroke == GLOW_GOLD]
    assert len(main) == 1 and main[0].center == CENTER and main[0].r == 40 and main[0].width == MARKER_STROKE
    assert len(glow) == 9 and max(p.r for p in glow) > 40
    assert not any(isinstance(p, PRect) for p in prims)


def test_la_flecha_del_circulo_sale_de_su_borde_no_de_la_caja():
    m = Marker("m", RECT, ArrowSide.RIGHT, shape=MarkerShape.CIRCLE)
    start, tip = marker_arrow(m, _doc(m), 1.0)
    assert tip == pytest.approx((246.0, 140.0))          # borde derecho del circulo (200 + 40) + hueco 6
    assert start == pytest.approx((318.0, 140.0))


def test_el_ovalo_a_mano_es_un_trazo_cerrado_con_temblor_estable():
    m = Marker("m", RECT, ArrowSide.NONE, shape=MarkerShape.SKETCH_OVAL)
    prims = marker_primitives(m, 1.0, ArrowSide.NONE)
    main = [p for p in prims if isinstance(p, PPolyline) and p.stroke == RED]
    glow = [p for p in prims if isinstance(p, PPolyline) and p.stroke == GLOW_GOLD]
    assert len(main) == 1 and len(glow) == 9
    pts = main[0].points
    assert len(pts) > 40
    # el trazo da mas de una vuelta con un solape largo y cabe casi justo en el rectangulo
    import math
    angles = [math.atan2(y - CENTER[1], x - CENTER[0]) for x, y in pts]
    sweep = sum((b - a + math.pi) % math.tau - math.pi for a, b in zip(angles, angles[1:]))
    assert abs(sweep) > math.tau + 0.5
    xs, ys = [x for x, _ in pts], [y for _, y in pts]
    assert min(xs) >= RECT.x - 6 and max(xs) <= RECT.right + 6
    assert min(ys) >= RECT.y - 6 and max(ys) <= RECT.bottom + 6
    # estable entre llamadas, pero cada marcador tiembla distinto
    again = marker_primitives(m, 1.0, ArrowSide.NONE)
    assert [p for p in again if isinstance(p, PPolyline) and p.stroke == RED][0].points == pts
    other = Marker("otro", RECT, ArrowSide.NONE, shape=MarkerShape.SKETCH_OVAL)
    other_pts = [p for p in marker_primitives(other, 1.0, ArrowSide.NONE) if isinstance(p, PPolyline) and p.stroke == RED][0].points
    assert other_pts != pts


def test_el_ovalo_se_solapa_al_cerrar_sin_cruzarse():
    m = Marker("m", RECT, ArrowSide.NONE, shape=MarkerShape.SKETCH_OVAL, glow=False)
    pts = [p for p in marker_primitives(m, 1.0, ArrowSide.NONE) if isinstance(p, PPolyline)][0].points

    def cruzan(a, b, c, d):
        def orient(p, q, r):
            return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        o1, o2, o3, o4 = orient(a, b, c), orient(a, b, d), orient(c, d, a), orient(c, d, b)
        return o1 * o2 < -1e-9 and o3 * o4 < -1e-9

    edges = list(zip(pts, pts[1:]))
    for i, (a, b) in enumerate(edges):
        for j in range(i + 2, len(edges)):
            c, d = edges[j]
            if i == 0 and j == len(edges) - 1:
                continue     # el primero y el ultimo comparten el punto de partida del recorrido
            assert not cruzan(a, b, c, d), (i, j)
    # el tramo final (el que cierra) queda por dentro de la primera pasada
    import math
    r = lambda p: math.hypot((p[0] - CENTER[0]) / (RECT.w / 2), (p[1] - CENTER[1]) / (RECT.h / 2))  # noqa: E731
    assert r(pts[-1]) < r(pts[0])


def test_la_flecha_del_ovalo_a_mano_sigue_saliendo_del_lado_del_rectangulo():
    m = Marker("m", RECT, ArrowSide.TOP, shape=MarkerShape.SKETCH_OVAL)
    start, tip = marker_arrow(m, _doc(m), 1.0)
    assert tip == pytest.approx((200.0, 94.0)) and start == pytest.approx((200.0, 22.0))
    assert any(isinstance(p, PLine) for p in marker_primitives(m, 1.0, ArrowSide.TOP))


def test_los_rectangulos_de_siempre_siguen_dibujandose_igual():
    prims = marker_primitives(Marker("m", RECT, ArrowSide.NONE), 1.0, ArrowSide.NONE)
    assert any(isinstance(p, PRect) and p.stroke == RED for p in prims)
    assert not any(isinstance(p, (PCircle, PPolyline)) for p in prims)


# --- seleccion -------------------------------------------------------------

def test_el_circulo_se_agarra_por_su_borde_y_no_por_las_esquinas_de_la_caja():
    m = Marker("m", RECT, ArrowSide.NONE, shape=MarkerShape.CIRCLE)
    assert edit.hit_item(m, (200.0, 100.0), 6.0, 1.0)               # arriba del circulo
    assert not edit.hit_item(m, (105.0, 105.0), 6.0, 1.0)           # esquina de la caja, fuera del circulo
    assert not edit.hit_item(m, CENTER, 6.0, 1.0)                   # el interior deja pasar el clic
    assert edit.hit_test([m], CENTER, 6.0, 1.0) == "m"              # ...pero sin nada debajo, lo selecciona


# --- interfaz --------------------------------------------------------------

pytest.importorskip("PySide6")

from PIL import Image
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication

from ui.annotate.controller import Tool
from ui.annotate.tab import AnnotateTab


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def tab(qapp, tmp_path):
    Image.new("RGB", (800, 500), (255, 255, 255)).save(tmp_path / "cap.png")
    t = AnnotateTab()
    t.resize(1300, 800)
    t.show()
    QApplication.processEvents()
    t.load_capture(tmp_path / "cap.png")
    t.controller.set_style_scale(1.0)
    QApplication.processEvents()
    return t


def _mouse(canvas, kind, image_pt, buttons=Qt.LeftButton, button=Qt.LeftButton):
    pos = canvas.image_to_view(image_pt)
    QApplication.sendEvent(canvas, QMouseEvent(kind, pos, pos, button, buttons, Qt.NoModifier))


def drag(canvas, a, b):
    _mouse(canvas, QEvent.MouseButtonPress, a)
    _mouse(canvas, QEvent.MouseMove, b, buttons=Qt.LeftButton, button=Qt.NoButton)
    _mouse(canvas, QEvent.MouseButtonRelease, b, buttons=Qt.NoButton)


def test_el_menu_de_forma_elige_la_forma_y_activa_la_herramienta(tab):
    action = tab.marker_shape_actions[Tool.MARKER_PLAIN][MarkerShape.SKETCH_OVAL]
    action.trigger()
    assert tab.controller.marker_shape is MarkerShape.SKETCH_OVAL
    assert tab.controller.tool is Tool.MARKER_PLAIN and action.isChecked()
    drag(tab.canvas, (100, 100), (300, 180))
    assert tab.doc.items[0].shape is MarkerShape.SKETCH_OVAL and tab.doc.items[0].arrow is ArrowSide.NONE
    # Marco con flecha comparte la forma elegida
    tab.marker_shape_actions[Tool.MARKER][MarkerShape.CIRCLE].trigger()
    assert tab.controller.tool is Tool.MARKER and tab.controller.marker_shape is MarkerShape.CIRCLE
    assert not action.isChecked()


def test_el_panel_cambia_la_forma_del_seleccionado_y_la_recuerda(tab):
    tab.tool_buttons[Tool.MARKER_PLAIN].click()
    drag(tab.canvas, (100, 100), (300, 180))
    QApplication.processEvents()
    combo = tab.panel._marker_box_shape
    assert combo.currentData() == "rect"
    combo.setCurrentIndex(combo.findData(MarkerShape.CIRCLE.value))
    assert tab.doc.items[0].shape is MarkerShape.CIRCLE
    assert tab.controller.marker_shape is MarkerShape.CIRCLE     # el siguiente marco ya nace circulo
    assert tab.marker_shape_actions[Tool.MARKER_PLAIN][MarkerShape.CIRCLE].isChecked()


def test_un_marco_nuevo_sin_flecha_estrena_la_flecha_dinamica_al_agregarla(tab):
    tab.tool_buttons[Tool.MARKER_PLAIN].click()
    drag(tab.canvas, (100, 100), (300, 180))
    m = tab.doc.items[0]
    assert m.arrow is ArrowSide.NONE
    assert m.arrow_body is ArrowBody.TAPERED and m.arrow_width == DYNAMIC_ARROW_WIDTH
    assert m.arrow_head_size == DYNAMIC_HEAD_SIZE and m.arrow_shadow
    combo = tab.panel._marker_arrow
    combo.setCurrentIndex(combo.findData(ArrowSide.RIGHT.value))
    m = tab.doc.items[0]
    assert m.arrow is ArrowSide.RIGHT and m.arrow_body is ArrowBody.TAPERED and m.arrow_shadow


def test_un_marco_viejo_sin_flecha_tambien_estrena_la_dinamica_al_agregarla(tab):
    tab.doc.items.append(Marker("a1", Rect(100, 100, 100, 60), ArrowSide.NONE))
    tab.controller.select("a1")
    tab.panel.sync()
    combo = tab.panel._marker_arrow
    combo.setCurrentIndex(combo.findData(ArrowSide.LEFT.value))
    m = tab.doc.items[0]
    assert m.arrow is ArrowSide.LEFT
    assert m.arrow_body is ArrowBody.TAPERED and m.arrow_width == DYNAMIC_ARROW_WIDTH
    assert m.arrow_head_size == DYNAMIC_HEAD_SIZE and m.arrow_shadow
