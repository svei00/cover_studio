"""Trazado de la flecha del Marcador: recta (la de siempre), con codo L o Z, o curva; se dibuja, se guarda, se toca y se arrastra."""
from __future__ import annotations

import math
from dataclasses import replace
from pathlib import Path

from core.annotate import edit, io
from core.annotate.edit import Handle
from core.annotate.model import AnnotationDoc, ArrowBody, ArrowSide, ConnectorRoute, Marker, Rect
from core.annotate.primitives import PPolygon, build_primitives, marker_arrow_path
from core.annotate import style
from core.annotate.style import DEFAULT_CURVE_BEND

RECT = Rect(100, 100, 80, 40)
START, TIP = (300.0, 300.0), (200.0, 200.0)


def _marker(**kw) -> Marker:
    return Marker("m", RECT, ArrowSide.LEFT, arrow_start=START, arrow_tip=TIP, **kw)


def _arrows(m: Marker) -> dict:
    return {m.id: (START, TIP)}


def test_por_defecto_la_flecha_es_recta_como_siempre():
    m = _marker()
    assert m.arrow_route is ConnectorRoute.STRAIGHT
    assert marker_arrow_path(m, START, TIP) == [START, TIP]
    assert edit.item_handles(m, _arrows(m)).get(Handle.MID) is None


def test_con_codo_L_el_camino_tiene_una_esquina():
    m = _marker(arrow_route=ConnectorRoute.ELBOW)
    path = marker_arrow_path(m, START, TIP)
    assert len(path) == 3 and path[0] == START and path[-1] == TIP
    assert path[1] in ((TIP[0], START[1]), (START[0], TIP[1]))


def test_con_codo_Z_hay_asa_del_medio_y_arrastrarla_cambia_el_split():
    m = _marker(arrow_route=ConnectorRoute.ELBOW, arrow_elbow_z=True)
    assert len(marker_arrow_path(m, START, TIP)) == 4
    mid = edit.item_handles(m, _arrows(m))[Handle.MID]
    assert mid == (250.0, 250.0)
    moved = edit.resize_item(m, Handle.MID, (230.0, 250.0), arrows=_arrows(m))
    assert abs(moved.arrow_elbow_split - 0.7) < 1e-9
    assert moved.arrow_start == START and moved.arrow_tip == TIP   # arrastrar el asa fija la flecha donde esta


def test_curva_tiene_asa_y_arrastrarla_dobla_el_arco():
    m = _marker(arrow_route=ConnectorRoute.CURVE)
    path = marker_arrow_path(m, START, TIP)
    assert len(path) > 3
    apex = edit.item_handles(m, _arrows(m))[Handle.MID]
    chord_mid = ((START[0] + TIP[0]) / 2, (START[1] + TIP[1]) / 2)
    assert math.dist(apex, chord_mid) > 1
    moved = edit.resize_item(m, Handle.MID, (chord_mid[0] + 40, chord_mid[1] - 40), arrows=_arrows(m))
    assert moved.arrow_curve_bend != m.arrow_curve_bend
    assert moved.arrow_route is ConnectorRoute.CURVE


def test_el_asa_del_medio_sin_curva_ni_Z_no_existe():
    for kw in ({}, {"arrow_route": ConnectorRoute.ELBOW}):
        m = _marker(**kw)
        assert Handle.MID not in edit.item_handles(m, _arrows(m))


def test_se_dibuja_siguiendo_el_trazado():
    straight = _marker(arrow_body=ArrowBody.TAPERED)
    curved = replace(straight, arrow_route=ConnectorRoute.CURVE)
    doc = lambda m: AnnotationDoc(Path("x.png"), (800, 600), [m])

    def body_box(m):
        polys = [p for p in build_primitives(doc(m)) if isinstance(p, PPolygon) and p.fill == style.RED and len(p.points) != 3]
        xs = [x for p in polys for x, _ in p.points]
        ys = [y for p in polys for _, y in p.points]
        return min(xs), min(ys), max(xs), max(ys)

    assert body_box(straight) != body_box(curved)


def test_se_toca_la_flecha_por_su_curva_y_no_por_la_cuerda():
    m = _marker(arrow_route=ConnectorRoute.CURVE, arrow_curve_bend=0.5)
    apex = edit.item_handles(m, _arrows(m))[Handle.MID]
    far_from_rect = m.rect.right + 400
    assert far_from_rect > apex[0]
    assert edit.hit_item(m, apex, 4.0, 1.0, _arrows(m))
    assert edit.hit_marker_part(m, apex, 4.0, _arrows(m)) == "arrow"
    chord_mid = ((START[0] + TIP[0]) / 2, (START[1] + TIP[1]) / 2)
    assert not edit.hit_item(m, chord_mid, 4.0, 1.0, _arrows(m))


def test_se_guarda_y_se_carga():
    m = _marker(arrow_route=ConnectorRoute.ELBOW, arrow_elbow_vertical_first=True, arrow_elbow_z=True,
                arrow_elbow_split=0.3, arrow_curve_bend=-0.4)
    assert io.item_from_dict(io.item_to_dict(m)) == m


def test_un_proyecto_viejo_abre_con_la_flecha_recta():
    data = io.item_to_dict(Marker("m", RECT))
    for key in ("arrow_route", "arrow_elbow_vertical_first", "arrow_elbow_z", "arrow_elbow_split", "arrow_curve_bend"):
        del data[key]
    old = io.item_from_dict(data)
    assert old.arrow_route is ConnectorRoute.STRAIGHT and old.arrow_curve_bend == DEFAULT_CURVE_BEND


def test_valores_invalidos_caen_al_de_siempre():
    data = io.item_to_dict(Marker("m", RECT))
    data.update(arrow_route="zigzag", arrow_curve_bend=99, arrow_elbow_split=-3)
    m = io.item_from_dict(data)
    assert m.arrow_route is ConnectorRoute.STRAIGHT and m.arrow_curve_bend == DEFAULT_CURVE_BEND and m.arrow_elbow_split == 0.5


# --- interfaz --------------------------------------------------------------

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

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


def _drag(canvas, a, b):
    _mouse(canvas, QEvent.MouseButtonPress, a)
    _mouse(canvas, QEvent.MouseMove, b, buttons=Qt.LeftButton, button=Qt.NoButton)
    _mouse(canvas, QEvent.MouseButtonRelease, b, buttons=Qt.NoButton)


@pytest.fixture
def marker(tab):
    tab.tool_buttons[Tool.MARKER].click()
    _drag(tab.canvas, (200, 200), (400, 280))
    tab.tool_buttons[Tool.SELECT].click()
    QApplication.processEvents()
    return tab.doc.items[0]


def _shown(tab, widget) -> bool:
    """Si el control se ve en el panel (las filas se ocultan en bloque, el control en si no queda oculto)."""
    return widget.isVisibleTo(tab.panel)


def _pick_route(tab, route):
    combo = tab.panel._marker_route
    combo.setCurrentIndex(combo.findData(route.value))


def test_el_marcador_nuevo_nace_con_flecha_recta(tab, marker):
    assert marker.arrow_route is ConnectorRoute.STRAIGHT


def test_elegir_curvo_en_el_panel_curva_la_flecha_y_es_un_paso(tab, marker):
    pasos = tab.controller.stack.count()
    _pick_route(tab, ConnectorRoute.CURVE)
    assert tab.doc.items[0].arrow_route is ConnectorRoute.CURVE
    assert tab.controller.stack.count() == pasos + 1
    assert _shown(tab, tab.panel._marker_bend) and not _shown(tab, tab.panel._marker_shape)
    assert Handle.MID in edit.item_handles(tab.doc.items[0], tab.controller.marker_arrows())
    tab.controller.undo()
    assert tab.doc.items[0].arrow_route is ConnectorRoute.STRAIGHT


def test_arrastrar_el_asa_del_medio_dobla_la_flecha_y_la_deja_propia(tab, marker):
    _pick_route(tab, ConnectorRoute.CURVE)
    arrow = tab.controller.marker_arrows()[tab.doc.items[0].id]
    handle = edit.item_handles(tab.doc.items[0], {tab.doc.items[0].id: arrow})[Handle.MID]
    pasos = tab.controller.stack.count()
    _drag(tab.canvas, handle, (handle[0] + 10, handle[1] + 60))
    m = tab.doc.items[0]
    assert m.custom_arrow and m.arrow_route is ConnectorRoute.CURVE
    assert m.arrow_curve_bend != DEFAULT_CURVE_BEND
    assert tab.controller.stack.count() == pasos + 1


def test_con_codo_el_panel_muestra_forma_y_salida(tab, marker):
    _pick_route(tab, ConnectorRoute.ELBOW)
    panel = tab.panel
    assert _shown(tab, panel._marker_shape) and _shown(tab, panel._marker_vertical_first)
    assert not _shown(tab, panel._marker_split) and not _shown(tab, panel._marker_bend)
    panel._marker_shape.setCurrentIndex(panel._marker_shape.findData("z"))
    assert tab.doc.items[0].arrow_elbow_z and _shown(tab, panel._marker_split)


def test_sin_flecha_no_se_ve_el_trazado(tab):
    tab.tool_buttons[Tool.MARKER_PLAIN].click()
    _drag(tab.canvas, (200, 200), (400, 280))
    assert not _shown(tab, tab.panel._marker_route)
