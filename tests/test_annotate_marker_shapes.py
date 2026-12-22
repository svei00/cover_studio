import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path

from dataclasses import replace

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
    PPolygon,
    PPolyline,
    PRect,
    marker_angle,
    marker_arrow,
    marker_outline_box,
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


def _brush(m, scale=1.0):
    return [p for p in marker_primitives(m, scale, ArrowSide.NONE) if isinstance(p, PPolygon) and p.fill == RED]


def test_el_ovalo_de_pincel_es_una_brocha_rellena_con_temblor_estable():
    m = Marker("m", RECT, ArrowSide.NONE, shape=MarkerShape.SKETCH_OVAL)
    prims = marker_primitives(m, 1.0, ArrowSide.NONE)
    glow = [p for p in prims if isinstance(p, PPolyline) and p.stroke == GLOW_GOLD]
    brush = _brush(m)
    assert len(brush) == 1 and len(glow) == 9
    pts = brush[0].points
    assert len(pts) > 200 and brush[0].stroke is None
    xs, ys = [x for x, _ in pts], [y for _, y in pts]
    # cabe casi justo en el rectangulo; solo el rabito final sale un poco por la derecha
    assert min(xs) >= RECT.x - 6 and max(xs) <= RECT.right + 14
    assert min(ys) >= RECT.y - 6 and max(ys) <= RECT.bottom + 6
    # estable entre llamadas, pero cada marcador tiembla distinto
    assert _brush(m)[0].points == pts
    other = Marker("otro", RECT, ArrowSide.NONE, shape=MarkerShape.SKETCH_OVAL)
    assert _brush(other)[0].points != pts


def test_el_ovalo_de_pincel_da_vuelta_y_media_y_sale_en_un_rabito_hacia_afuera():
    import math
    from core.annotate import brush_oval, style
    line = brush_oval.centerline(CENTER, RECT.w / 2, RECT.h / 2, (0.0, 0.0, 0.0, 0.0))
    angles = [math.atan2((y - CENTER[1]) / (RECT.h / 2), (x - CENTER[0]) / (RECT.w / 2)) for x, y in line]
    sweep = sum((b - a + math.pi) % math.tau - math.pi for a, b in zip(angles, angles[1:]))
    assert sweep == pytest.approx(style.SKETCH_OVAL_SWEEP, abs=0.2) and sweep > math.tau + 2
    r = lambda p: math.hypot((p[0] - CENTER[0]) / (RECT.w / 2), (p[1] - CENTER[1]) / (RECT.h / 2))  # noqa: E731
    assert r(line[-1]) > r(line[0])                       # el rabito sale por fuera de la vuelta inicial
    assert min(r(p) for p in line[len(line) * 7 // 10:]) < r(line[0])   # la segunda pasada va por dentro


def test_el_grosor_de_la_brocha_nace_romo_engrosa_y_termina_en_punta():
    from core.annotate import brush_oval
    line = brush_oval.centerline(CENTER, RECT.w / 2, RECT.h / 2, (0.0, 0.0, 0.0, 0.0))
    widths = brush_oval._widths(line, CENTER, 12.0)
    assert widths[0] < 0.4 * max(widths) and widths[-1] < 0.1 * max(widths)
    assert max(widths) == pytest.approx(12.0, rel=0.3)
    assert all(w >= 0 for w in widths)


def test_el_ovalo_de_pincel_no_se_degenera_en_tamanos_extremos():
    for rect in (Rect(0, 0, 400, 6), Rect(0, 0, 6, 400), Rect(0, 0, 3, 3), Rect(0, 0, 0, 0)):
        m = Marker("m", rect, ArrowSide.TOP, shape=MarkerShape.SKETCH_OVAL)
        marker_primitives(m, 1.0, ArrowSide.TOP)          # no revienta
    m = Marker("m", Rect(0, 0, 400, 6), ArrowSide.NONE, shape=MarkerShape.SKETCH_OVAL, glow=False)
    for x, y in _brush(m)[0].points:
        assert -20 <= y <= 26                              # la brocha se limita al alto del ovalo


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


# --- ovalo regular y giro ----------------------------------------------------


def _poly(m):
    prims = marker_primitives(m, 1.0, ArrowSide.NONE)
    return [p for p in prims if isinstance(p, PPolygon) and (p.stroke == RED or p.fill == RED)][0].points


def _size(points):
    xs, ys = [x for x, _ in points], [y for _, y in points]
    return max(xs) - min(xs), max(ys) - min(ys)


def test_el_ovalo_regular_toma_las_proporciones_del_rectangulo():
    m = Marker("m", RECT, ArrowSide.NONE, shape=MarkerShape.OVAL, glow=False)
    assert _size(_poly(m)) == pytest.approx((200.0, 80.0))
    loaded = item_from_dict(item_to_dict(m))
    assert loaded.shape is MarkerShape.OVAL


@pytest.mark.parametrize("shape", [MarkerShape.OVAL, MarkerShape.SKETCH_OVAL])
def test_girar_90_grados_deja_el_ovalo_vertical_sobre_el_mismo_centro(shape):
    flat = Marker("m", RECT, ArrowSide.NONE, shape=shape, glow=False)
    tall = Marker("m", RECT, ArrowSide.NONE, shape=shape, glow=False, angle=90.0)
    w, h = _size(_poly(flat))
    assert _size(_poly(tall)) == pytest.approx((h, w))
    assert marker_outline_box(tall).center == pytest.approx(CENTER)
    assert (marker_outline_box(tall).w, marker_outline_box(tall).h) == pytest.approx((80.0, 200.0))


def test_el_giro_y_el_espejo_se_guardan_y_un_valor_raro_no_rompe():
    m = Marker("m", RECT, shape=MarkerShape.SKETCH_OVAL, angle=135.0, flip=True)
    assert item_from_dict(item_to_dict(m)) == m
    bad = dict(item_to_dict(m), angle="x", flip="si")
    loaded = item_from_dict(bad)
    assert loaded.angle == 0.0 and loaded.flip is False


def test_el_rectangulo_y_el_circulo_ignoran_el_giro():
    for shape in (MarkerShape.RECT, MarkerShape.CIRCLE):
        m = Marker("m", RECT, shape=shape, angle=90.0)
        assert marker_angle(m) == 0.0
        assert marker_primitives(m, 1.0, ArrowSide.TOP) == marker_primitives(replace(m, angle=0.0), 1.0, ArrowSide.TOP)
        assert edit.Handle.ROTATE not in edit.item_handles(m)


def test_el_espejo_voltea_la_brochada():
    m = Marker("m", RECT, ArrowSide.NONE, shape=MarkerShape.SKETCH_OVAL, glow=False)
    mirrored = _poly(replace(m, flip=True))
    for (x1, y1), (x2, y2) in zip(_poly(m), mirrored):
        assert x2 == pytest.approx(2 * CENTER[0] - x1) and y2 == pytest.approx(y1)


def test_el_asa_azul_gira_el_ovalo_con_iman_en_los_angulos_rectos():
    m = Marker("m", RECT, ArrowSide.NONE, shape=MarkerShape.OVAL)
    handle = edit.item_handles(m)[edit.Handle.ROTATE]
    assert handle == pytest.approx((200.0, 100.0 - edit.ROTATE_HANDLE_GAP))
    assert edit.resize_item(m, edit.Handle.ROTATE, (300.0, 142.0)).angle == 90.0      # casi a la derecha: iman
    assert edit.resize_item(m, edit.Handle.ROTATE, (200.0, 300.0)).angle == 180.0     # abajo: invertido
    assert edit.resize_item(m, edit.Handle.ROTATE, (100.0, 140.0)).angle == 270.0
    assert edit.resize_item(m, edit.Handle.ROTATE, (250.0, 60.0)).angle == pytest.approx(32.0)


def test_redimensionar_un_ovalo_girado_deja_quieto_el_lado_opuesto():
    m = Marker("m", RECT, ArrowSide.NONE, shape=MarkerShape.OVAL, angle=90.0)
    handles = edit.item_handles(m)
    anchor, grabbed = handles[edit.Handle.W], handles[edit.Handle.E]     # girado 90: W queda arriba y E abajo
    assert grabbed == pytest.approx((200.0, 240.0)) and anchor == pytest.approx((200.0, 40.0))
    bigger = edit.resize_item(m, edit.Handle.E, (200.0, 290.0))
    after = edit.item_handles(bigger)
    assert after[edit.Handle.W] == pytest.approx(anchor) and after[edit.Handle.E] == pytest.approx((200.0, 290.0))
    assert (bigger.rect.w, bigger.rect.h) == pytest.approx((250.0, 80.0)) and bigger.angle == 90.0


def test_un_ovalo_girado_se_agarra_y_se_flecha_por_donde_se_ve():
    m = Marker("m", RECT, ArrowSide.TOP, shape=MarkerShape.OVAL, angle=90.0)
    assert edit.hit_item(m, (200.0, 40.0), 4.0, 1.0)          # el borde de arriba ya girado
    assert not edit.hit_item(m, (100.0, 140.0), 4.0, 1.0)     # donde estaba antes de girar, ya no
    start, tip = marker_arrow(m, _doc(m), 1.0)
    assert tip == pytest.approx((200.0, 34.0))
    assert edit.cursor_handle(m, edit.Handle.N) is edit.Handle.E


def test_arrastrar_el_asa_azul_en_la_herramienta_gira_el_marco_y_el_panel_lo_muestra(tab):
    tab.controller.set_marker_shape(MarkerShape.OVAL)
    tab.controller.set_tool(Tool.MARKER_PLAIN)
    tab.controller.press((100.0, 100.0), 4.0)
    tab.controller.move((300.0, 180.0))
    tab.controller.release((300.0, 180.0))
    m = tab.doc.items[0]
    tab.controller.set_tool(Tool.SELECT)
    tab.controller.select(m.id)
    start = edit.item_handles(m, scale=tab.controller.scale())[edit.Handle.ROTATE]
    tab.controller.press(start, 4.0)
    tab.controller.move((300.0, 140.0))
    tab.controller.release((300.0, 140.0))
    assert tab.doc.items[0].angle == 90.0 and tab.doc.items[0].rect == m.rect
    assert tab.panel._marker_angle.value() == 90
    tab.controller.undo()
    assert tab.doc.items[0].angle == 0.0
