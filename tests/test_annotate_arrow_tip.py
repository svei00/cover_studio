"""La punta de la flecha termina en VERTICE: el palo se acorta para acabar dentro del triangulo. Si llegara al vertice, como el
triangulo se estrecha a cero ahi, el palo (grueso y de remate plano) asomaria a los lados y la punta se veria roma (visto al hacer
zoom, 2026-12-05)."""

import io
import math
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from dataclasses import replace

import pytest
import resvg_py
from PIL import Image

from core.annotate import style
from core.annotate.model import AnnotationDoc, Arrow, ArrowBody, ConnectorRoute, HeadStyle
from core.annotate.primitives import PLine, PPath, _trim_route, arrow_primitives
from core.annotate.svg import build_svg

HEAD = style.ARROW_HEAD
INSET = HEAD * style.ARROW_SHAFT_INSET


def test_el_palo_acaba_dentro_de_la_punta_y_no_en_el_vertice():
    a = Arrow("a", (0.0, 0.0), (200.0, 0.0), glow=False)
    line = [p for p in arrow_primitives(a, 1.0) if isinstance(p, PLine)][0]
    assert line.b == (200.0 - INSET, 0.0)
    assert INSET < HEAD * 1.3                      # y aun asi queda tapado por el triangulo (que mide 1.3 de largo)


def test_con_codo_y_con_curva_se_recorre_el_ultimo_tramo():
    codo = Arrow("a", (100.0, 100.0), (300.0, 220.0), glow=False, route=ConnectorRoute.ELBOW)
    path = [p for p in arrow_primitives(codo, 1.0) if isinstance(p, PPath)][0]
    assert path.points[-1] == (300.0, 220.0 - INSET)
    curva = Arrow("c", (100.0, 100.0), (400.0, 100.0), glow=False, route=ConnectorRoute.CURVE, curve_bend=0.3)
    cp = [p for p in arrow_primitives(curva, 1.0) if isinstance(p, PPath)][0]
    assert math.hypot(cp.points[-1][0] - 400.0, cp.points[-1][1] - 100.0) == pytest.approx(INSET, abs=1.5)


def test_la_linea_sin_puntas_no_se_acorta():
    linea = Arrow("l", (0.0, 0.0), (100.0, 0.0), glow=False, head_end=HeadStyle.NONE)
    p = [p for p in arrow_primitives(linea, 1.0) if isinstance(p, PLine)][0]
    assert (p.a, p.b) == ((0.0, 0.0), (100.0, 0.0))


def test_el_punto_no_se_acorta():
    p = [p for p in arrow_primitives(Arrow("a", (0.0, 0.0), (100.0, 0.0), glow=False, head_end=HeadStyle.DOT), 1.0) if isinstance(p, PLine)][0]
    assert p.b == (100.0, 0.0)


def test_una_flecha_corta_no_desaparece():
    corta = Arrow("a", (0.0, 0.0), (10.0, 0.0), glow=False)
    line = [p for p in arrow_primitives(corta, 1.0) if isinstance(p, PLine)][0]
    assert line.b[0] > line.a[0]                  # nunca se come mas de la mitad del largo


def test_trim_route_recorre_varios_tramos():
    ruta = ((0.0, 0.0), (10.0, 0.0), (10.0, 10.0))
    assert _trim_route(ruta, 0.0, 4.0) == ((0.0, 0.0), (10.0, 0.0), (10.0, 6.0))
    assert _trim_route(ruta, 0.0, 12.0)[-1] == pytest.approx((10.0, 10.0 - 9.0))   # limitada al 45 % del total (20 px -> 9 px)
    assert _trim_route(ruta, 0.0, 0.0) == ruta


def _render(item, size=(300, 100)):
    from pathlib import Path
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        bg = Path(d) / "bg.png"
        Image.new("RGB", size, (255, 255, 255)).save(bg)
        doc = AnnotationDoc(bg, size, [item], style_scale=1.0)
        png = resvg_py.svg_to_bytes(svg_string=build_svg(doc), width=size[0], height=size[1])
    return Image.open(io.BytesIO(bytes(png))).convert("L")


@pytest.mark.parametrize("body", [ArrowBody.UNIFORM, ArrowBody.TAPERED])
def test_visto_en_pixeles_la_punta_es_un_vertice_sin_palo_asomando(body):
    # flecha horizontal con la punta en x=250: a 1 px antes del vertice solo debe haber pintado un hilo, no el grosor del palo
    img = _render(Arrow("a", (20.0, 50.0), (250.0, 50.0), glow=False, body=body))
    px = img.load()
    painted = [y for y in range(100) if px[248, y] < 250]
    assert 0 < len(painted) <= 4      # un hilo (el borde del triangulo), no los 5 px del palo
    # y justo pasado el vertice no hay nada (el palo no lo rebasa)
    assert not any(px[x, y] < 200 for x in range(252, 260) for y in range(100))
