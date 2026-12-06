"""Forma de la flecha del Marcador: los mismos rasgos que la flecha dinamica (cuerpo conico, grosor, punta grande, sombra suave).
Los valores por defecto del MODELO son la flecha de siempre (un proyecto viejo abre identico); la herramienta Marcador crea la
dinamica."""

import math
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from dataclasses import replace

import pytest
from PIL import Image

from core.annotate import style
from core.annotate.io import item_from_dict, item_to_dict
from core.annotate.model import AnnotationDoc, ArrowBody, ArrowSide, Marker, Rect, StepBadge
from core.annotate.primitives import (
    PLine,
    PPolygon,
    marker_arrow,
    marker_arrow_length_factor,
    marker_primitives,
    resolve_arrow_side,
)

M = Marker("m", Rect(300.0, 200.0, 100.0, 60.0))
DYNAMIC = replace(M, arrow_body=ArrowBody.TAPERED, arrow_width=style.DYNAMIC_ARROW_WIDTH,
                  arrow_head_size=style.DYNAMIC_HEAD_SIZE, arrow_shadow=True)
BLACK = "#000000"


def _doc(*items):
    return AnnotationDoc(image_path=None, image_size=(800, 500), items=list(items), style_scale=1.0)


# --- modelo y primitivas ----------------------------------------------------------------------------------------

def test_por_defecto_la_flecha_del_marcador_es_la_de_siempre():
    assert (M.arrow_body, M.arrow_width, M.arrow_head_size, M.arrow_shadow) == (ArrowBody.UNIFORM, style.MARKER_STROKE, 1.0, False)
    prims = marker_primitives(M, 1.0, ArrowSide.LEFT)
    assert not any(isinstance(p, PPolygon) and p.fill == BLACK for p in prims)       # sin sombra
    assert any(isinstance(p, PLine) and p.width == style.MARKER_STROKE for p in prims)
    assert marker_arrow_length_factor(M) == 1.0


def test_la_flecha_dinamica_dibuja_cuerpo_conico_sombra_y_punta_grande():
    prims = marker_primitives(DYNAMIC, 1.0, ArrowSide.LEFT)
    assert any(isinstance(p, PPolygon) and p.fill == BLACK for p in prims)           # la sombra
    cuerpo = [p for p in prims if isinstance(p, PPolygon) and p.fill == style.RED and len(p.points) == 4]
    assert cuerpo, "el cuerpo conico es un poligono de 4 puntos (recto)"
    punta = [p for p in prims if isinstance(p, PPolygon) and p.fill == style.RED and len(p.points) == 3][0]
    clasica = [p for p in marker_primitives(M, 1.0, ArrowSide.LEFT) if isinstance(p, PPolygon) and p.fill == style.RED][0]
    ancho = lambda poly: max(math.dist(poly.points[0], q) for q in poly.points[1:])
    assert ancho(punta) > 2 * ancho(clasica)


def test_la_flecha_dinamica_no_toca_el_recuadro():
    solo_recuadro = [p for p in marker_primitives(DYNAMIC, 1.0, ArrowSide.NONE)]
    assert solo_recuadro == marker_primitives(M, 1.0, ArrowSide.NONE)


def test_la_flecha_propia_movida_a_mano_tambien_usa_la_forma():
    m = replace(DYNAMIC, arrow_start=(500.0, 300.0), arrow_tip=(420.0, 250.0))
    prims = marker_primitives(m, 1.0, ArrowSide.RIGHT)
    assert any(isinstance(p, PPolygon) and p.fill == BLACK for p in prims)
    punta = [p for p in prims if isinstance(p, PPolygon) and p.fill == style.RED and len(p.points) == 3][0]
    assert punta.points[0] == (420.0, 250.0)


def test_la_flecha_automatica_se_alarga_con_la_punta_y_el_grosor_pero_nunca_menos_que_la_de_siempre():
    assert marker_arrow_length_factor(DYNAMIC) > 1.2
    chica = replace(M, arrow_width=2.0, arrow_head_size=0.6)
    assert marker_arrow_length_factor(chica) == 1.0
    largo = lambda m: math.dist(*marker_arrow(replace(m, arrow=ArrowSide.LEFT), _doc(m), 1.0))
    assert largo(DYNAMIC) > largo(M) == pytest.approx(style.ARROW_LENGTH)


def test_el_lado_auto_cuenta_con_el_largo_de_la_flecha_grande():
    # un paso a ~110 px a la izquierda: la flecha de siempre (91 px con su punta) no lo toca, la dinamica (mas larga) si
    paso = StepBadge("s", (390.0, 230.0), 1, size=10.0)
    clasica = replace(M, rect=Rect(500.0, 200.0, 100.0, 60.0))
    assert resolve_arrow_side(clasica, (800, 500), [paso], 1.0) is ArrowSide.LEFT
    dinamica = replace(DYNAMIC, rect=Rect(500.0, 200.0, 100.0, 60.0))
    assert resolve_arrow_side(dinamica, (800, 500), [paso], 1.0) is not ArrowSide.LEFT


# --- proyecto ---------------------------------------------------------------------------------------------------

def test_se_guarda_y_se_recupera_la_forma():
    assert item_from_dict(item_to_dict(DYNAMIC)) == DYNAMIC


def test_un_proyecto_viejo_sin_los_campos_nuevos_abre_identico():
    data = item_to_dict(M)
    for key in ("arrow_body", "arrow_width", "arrow_head_size", "arrow_shadow", "arrow_shadow_strength"):
        data.pop(key)
    assert item_from_dict(data) == M


def test_valores_invalidos_o_fuera_de_rango_caen_a_los_de_fabrica():
    data = item_to_dict(DYNAMIC)
    data.update(arrow_body="raro", arrow_width="x", arrow_head_size=999, arrow_shadow="si", arrow_shadow_strength=-3)
    m = item_from_dict(data)
    assert m.arrow_body is ArrowBody.UNIFORM and m.arrow_width == style.MARKER_STROKE
    assert m.arrow_head_size == 1.0 and m.arrow_shadow is False and m.arrow_shadow_strength == 1.0


# --- exportacion ------------------------------------------------------------------------------------------------

def test_la_flecha_dinamica_se_exporta_con_sombra_y_punta_en_vertice(tmp_path):
    import io

    import resvg_py
    from core.annotate.svg import build_svg

    bg = tmp_path / "c.png"
    Image.new("RGB", (800, 500), (255, 255, 255)).save(bg)
    m = replace(DYNAMIC, glow=False, arrow=ArrowSide.LEFT)
    doc = AnnotationDoc(bg, (800, 500), [m], style_scale=1.0)
    img = Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=build_svg(doc), width=800, height=500)))).convert("RGB")
    start, tip = marker_arrow(m, doc, 1.0)
    # la sombra se ve debajo del cuerpo y se desvanece
    y = int(tip[1])
    assert any(sum(img.getpixel((int(start[0] + 20), y + dy))) < 3 * 250 for dy in range(8, 14))
    assert img.getpixel((int(start[0] + 20), y + 70)) == (255, 255, 255)
    # y la punta es un vertice: justo antes de la punta solo hay un hilo
    col = int(tip[0]) - 2
    assert sum(1 for yy in range(500) if sum(img.getpixel((col, yy))) < 3 * 200) <= 6


# --- controlador y panel ----------------------------------------------------------------------------------------

pytest.importorskip("PySide6")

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
    QApplication.processEvents()
    return t


def _drag(canvas, a, b):
    for kind, pt, buttons, button in ((QEvent.MouseButtonPress, a, Qt.LeftButton, Qt.LeftButton),
                                      (QEvent.MouseMove, b, Qt.LeftButton, Qt.NoButton),
                                      (QEvent.MouseButtonRelease, b, Qt.NoButton, Qt.LeftButton)):
        pos = canvas.image_to_view(pt)
        QApplication.sendEvent(canvas, QMouseEvent(kind, pos, pos, button, buttons, Qt.NoModifier))


def test_la_herramienta_marcador_crea_la_flecha_dinamica(tab):
    tab.tool_buttons[Tool.MARKER].click()
    _drag(tab.canvas, (300.0, 200.0), (420.0, 260.0))
    m = tab.controller.selected_item()
    assert (m.arrow_body, m.arrow_width, m.arrow_head_size, m.arrow_shadow) == (
        ArrowBody.TAPERED, style.DYNAMIC_ARROW_WIDTH, style.DYNAMIC_HEAD_SIZE, True)


def test_el_panel_del_marcador_muestra_y_edita_la_forma_de_la_flecha(tab):
    tab.tool_buttons[Tool.MARKER].click()
    _drag(tab.canvas, (300.0, 200.0), (420.0, 260.0))
    p = tab.panel
    assert p._marker_body.currentData() == "tapered" and p._marker_shadow.isChecked()
    assert p._marker_head_size.value() == round(style.DYNAMIC_HEAD_SIZE * 100)
    p._marker_head_size.setValue(200)
    p._marker_shadow_strength.setValue(150)
    m = tab.controller.selected_item()
    assert m.arrow_head_size == 2.0 and m.arrow_shadow_strength == 1.5


def test_cambiar_el_cuerpo_del_marcador_ajusta_grosor_y_punta_en_un_paso(tab):
    tab.tool_buttons[Tool.MARKER].click()
    _drag(tab.canvas, (300.0, 200.0), (420.0, 260.0))
    p = tab.panel
    steps = tab.controller.stack.count()
    p._marker_body.setCurrentIndex(p._marker_body.findData("uniform"))
    m = tab.controller.selected_item()
    assert (m.arrow_body, m.arrow_width, m.arrow_head_size) == (ArrowBody.UNIFORM, style.MARKER_STROKE, 1.0)
    assert tab.controller.stack.count() == steps + 1
    tab.controller.undo()
    m = tab.controller.selected_item()
    assert (m.arrow_body, m.arrow_width, m.arrow_head_size) == (ArrowBody.TAPERED, style.DYNAMIC_ARROW_WIDTH, style.DYNAMIC_HEAD_SIZE)


def test_sin_flecha_no_se_ofrecen_los_controles_de_su_forma(tab):
    tab.tool_buttons[Tool.MARKER_PLAIN].click()
    _drag(tab.canvas, (300.0, 200.0), (420.0, 260.0))
    p = tab.panel
    assert not p._marker_body.isVisibleTo(p) and not p._marker_shadow.isVisibleTo(p)


def test_la_sombra_se_apaga_y_su_intensidad_se_oculta(tab):
    tab.tool_buttons[Tool.MARKER].click()
    _drag(tab.canvas, (300.0, 200.0), (420.0, 260.0))
    p = tab.panel
    assert p._marker_shadow_strength.isVisibleTo(p)
    p._marker_shadow.setChecked(False)
    assert not tab.controller.selected_item().arrow_shadow and not p._marker_shadow_strength.isVisibleTo(p)
