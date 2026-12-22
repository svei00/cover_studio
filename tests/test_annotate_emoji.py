"""Emojis como sello: el proyecto guarda el caracter, `emoji.py` lo rasteriza (Qt o Pillow) y se dibuja como imagen. Las pruebas
ponen un rasterizador propio (un cuadrado de color) para no depender de las fuentes de la maquina; el de Pillow se prueba aparte."""

import io
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from dataclasses import replace

import pytest
from PIL import Image

from core.annotate import edit, emoji, style
from core.annotate.bounds import item_box
from core.annotate.io import item_from_dict, item_to_dict
from core.annotate.model import AnnotationDoc, Emoji
from core.annotate.primitives import PImage, emoji_primitives, item_bounds
from core.annotate.svg import export_png

E = Emoji("e1", (200.0, 150.0), "👍")
RED = (220, 30, 30, 255)


def _fake(char: str, px: int) -> Image.Image:
    """Un cuadrado rojo que llena el sello (para medir donde se dibuja)."""
    return Image.new("RGBA", (px, px), RED)


@pytest.fixture(autouse=True)
def fake_renderer():
    emoji.set_renderer(_fake)
    yield
    emoji.set_renderer(None)


# --- el caracter --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("text, expected", [
    ("👍", "👍"), ("  👍 texto", "👍"), ("👍🏽", "👍🏽"), ("❤️x", "❤️"), ("1️⃣", "1️⃣"),
    ("🇲🇽🇲🇽", "🇲🇽"), ("👨‍💻!", "👨‍💻"), ("", ""), ("   ", ""),
    ("hola", ""), ("texto 👍 mas", "👍"), ("a1b2", ""), ("©", ""), ("©️", "©️"), ("™️", "™️"),
])
def test_first_emoji_toma_el_primero_con_sus_modificadores(text, expected):
    assert emoji.first_emoji(text) == expected


def test_el_selector_ofrece_emojis_utiles_sin_repetir():
    todos = [c for chars in emoji.CURATED.values() for c in chars]
    assert len(todos) == len(set(todos)) and len(todos) >= 40
    assert all(emoji.first_emoji(c) == c for c in todos)       # cada uno es UN emoji completo


# --- modelo y proyecto --------------------------------------------------------------------------------------------

def test_valores_por_defecto():
    e = Emoji("e", (0.0, 0.0))
    assert (e.char, e.size, e.shadow, e.shadow_strength, e.flip) == ("✅", style.EMOJI_SIZE, True, 1.0, False)


def test_se_guarda_y_se_recupera():
    sello = replace(E, size=40.0, shadow=False, shadow_strength=1.5, char="👨‍💻", flip=True)
    assert item_from_dict(item_to_dict(sello)) == sello
    data = item_to_dict(E)
    del data["flip"]
    assert item_from_dict(data).flip is False                                  # un proyecto viejo abre sin espejo


def test_datos_invalidos_caen_a_los_de_fabrica():
    data = item_to_dict(E)
    data.update(char="no es emoji? ", size="x", shadow_strength=99)
    e = item_from_dict(data)
    assert e.char == "✅"                                      # "no es emoji" no trae ninguno: el de fabrica
    assert e.size == style.EMOJI_SIZE and e.shadow_strength == 1.0
    data["char"] = ""
    assert item_from_dict(data).char == "✅"
    data.update(char="👍", size=9999)
    assert item_from_dict(data).size == style.EMOJI_SIZE


# --- primitivas ---------------------------------------------------------------------------------------------------

def test_el_sello_dibuja_sombra_y_despues_la_imagen():
    prims = emoji_primitives(E, 1.0)
    assert [type(p) for p in prims] == [PImage, PImage]
    sombra, imagen = prims
    assert imagen.key == emoji.image_key(E) == "emoji-e1" and sombra.key == emoji.shadow_key(E) == "emoji-e1-shadow"
    assert imagen.dest.w == imagen.dest.h == 2 * style.EMOJI_SIZE and imagen.dest.center == E.center
    assert sombra.dest.w > imagen.dest.w and sombra.dest.center[1] > imagen.dest.center[1]      # mas grande (el desenfoque) y mas abajo
    assert sombra.dest.center[0] == imagen.dest.center[0]


def test_sin_sombra_solo_la_imagen():
    assert [p.key for p in emoji_primitives(replace(E, shadow=False), 1.0)] == ["emoji-e1"]


def test_flip_da_la_imagen_y_la_sombra_en_espejo_horizontal():
    asimetrica = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    asimetrica.paste((255, 0, 0, 255), (0, 0, 6, 16))          # solo la mitad izquierda
    emoji.set_renderer(lambda c, p: asimetrica)
    normal = emoji.emoji_images([E])
    espejo = emoji.emoji_images([replace(E, flip=True)])
    base, girada = normal[emoji.image_key(E)], espejo[emoji.image_key(E)]
    assert base.tobytes() != girada.tobytes()
    assert girada.tobytes() == base.transpose(Image.Transpose.FLIP_LEFT_RIGHT).tobytes()
    sombra, sombra_espejo = normal[emoji.shadow_key(E)], espejo[emoji.shadow_key(E)]
    assert sombra_espejo.tobytes() == sombra.transpose(Image.Transpose.FLIP_LEFT_RIGHT).tobytes()
    assert emoji.emoji_images([replace(E, flip=True)])[emoji.image_key(E)] is girada      # cacheada (no se repinta distinto)
    assert emoji.emoji_images([E])[emoji.image_key(E)] is base


def test_la_sombra_es_la_silueta_del_emoji_desenfocada():
    forma = Image.new("RGBA", (320, 320), (0, 0, 0, 0))
    forma.paste((200, 50, 50, 255), (110, 110, 210, 210))                   # un cuadro chico en el centro
    emoji.set_renderer(lambda c, p: forma)
    sombra = emoji.render_shadow("x")
    assert sombra.size[0] > 320 and sombra.getpixel((sombra.width // 2, sombra.height // 2))[:3] == (0, 0, 0)
    centro = sombra.getpixel((sombra.width // 2, sombra.height // 2))[3]
    fuera = sombra.getpixel((5, 5))[3]
    borde = sombra.getpixel((sombra.width // 2 - 50 - 5, sombra.height // 2))[3]        # justo fuera del cuadro: se desvanece
    assert centro == pytest.approx(255 * style.EMOJI_SHADOW_OPACITY, abs=3) and fuera == 0 and 0 < borde < centro


def test_la_intensidad_escala_la_sombra():
    suave = emoji.render_shadow("👍", 0.5).getchannel("A").getextrema()[1]
    fuerte = emoji.render_shadow("👍", 2.0).getchannel("A").getextrema()[1]
    assert suave < fuerte


def test_la_escala_agranda_el_sello():
    assert emoji_primitives(E, 2.0)[-1].dest.w == 4 * style.EMOJI_SIZE


def test_cuenta_en_la_caja_dibujada_y_en_las_cajas_de_evitar_choques():
    doc = AnnotationDoc(image_path=None, image_size=(800, 600), items=[], style_scale=1.0)
    box = item_box(doc, E, 1.0)
    assert box.x <= E.center[0] - style.EMOJI_SIZE and box.right >= E.center[0] + style.EMOJI_SIZE
    assert box.y <= E.center[1] - style.EMOJI_SIZE and box.bottom >= E.center[1] + style.EMOJI_SIZE
    assert item_bounds(E, 1.0).w == 2 * style.EMOJI_SIZE


# --- edicion ------------------------------------------------------------------------------------------------------

def test_se_selecciona_dentro_de_su_cuadro_y_no_fuera():
    assert edit.hit_item(E, (200.0, 150.0), 6.0, 1.0)
    assert edit.hit_item(E, (200.0 + style.EMOJI_SIZE - 1, 150.0 - style.EMOJI_SIZE + 1), 6.0, 1.0)   # una esquina del cuadro
    assert not edit.hit_item(E, (200.0 + style.EMOJI_SIZE + 20, 150.0), 6.0, 1.0)
    assert edit.hit_test([E], (200.0, 150.0), 6.0, 1.0) == "e1"


def test_se_mueve_y_su_seleccion_es_su_cuadro():
    assert edit.move_item(E, 10.0, -5.0).center == (210.0, 145.0)
    r = edit.selection_rect(E, 1.0)
    assert (r.x, r.y, r.w, r.h) == (200.0 - style.EMOJI_SIZE, 150.0 - style.EMOJI_SIZE, 2 * style.EMOJI_SIZE, 2 * style.EMOJI_SIZE)


def test_el_asa_de_invertir_cambia_de_lado_y_voltea_el_emoji():
    lejos = style.EMOJI_SIZE + edit.FLIP_HANDLE_GAP
    assert edit.item_handles(E) == {edit.Handle.FLIP: (200.0 - lejos, 150.0)}
    assert edit.item_handles(replace(E, flip=True)) == {edit.Handle.FLIP: (200.0 + lejos, 150.0)}
    assert edit.hit_handle(E, (200.0 - lejos, 150.0), 6.0) is edit.Handle.FLIP
    assert edit.resize_item(E, edit.Handle.FLIP, (190.0, 150.0)).flip is False      # aun del lado izquierdo: no cambia
    assert edit.resize_item(E, edit.Handle.FLIP, (210.0, 150.0)).flip is True       # cruza el centro: espejo
    assert edit.resize_item(replace(E, flip=True), edit.Handle.FLIP, (190.0, 150.0)).flip is False
    # el asa sigue la escala del documento
    assert edit.item_handles(E, scale=2.0)[edit.Handle.FLIP] == (200.0 - 2 * lejos, 150.0)
    assert edit.hit_handle(E, (200.0 - 2 * lejos, 150.0), 6.0, scale=2.0) is edit.Handle.FLIP


# --- rasterizado --------------------------------------------------------------------------------------------------

def test_render_emoji_cachea_por_caracter_y_tamano():
    llamadas = []
    emoji.set_renderer(lambda c, p: llamadas.append((c, p)) or _fake(c, p))
    assert emoji.render_emoji("👍") is emoji.render_emoji("👍")
    assert len(llamadas) == 1
    emoji.render_emoji("✅")
    assert len(llamadas) == 2


def test_un_rasterizador_que_falla_no_tumba_nada():
    def roto(c, p):
        raise RuntimeError("fuente rara")
    emoji.set_renderer(roto)
    assert emoji.render_emoji("👍") is None
    assert emoji.emoji_images([E]) == {}


def test_emoji_images_trae_la_imagen_de_cada_sello_por_su_clave():
    imgs = emoji.emoji_images([E, replace(E, id="e2", char="✅"), Emoji("x", (0.0, 0.0), "👍")])
    assert set(imgs) == {"emoji-e1", "emoji-e2", "emoji-x", "emoji-e1-shadow", "emoji-e2-shadow", "emoji-x-shadow"}
    assert set(emoji.emoji_images([replace(E, shadow=False)])) == {"emoji-e1"}


def test_normalize_centra_y_llena_el_cuadro():
    glyph = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
    glyph.paste((10, 200, 10, 255), (60, 10, 90, 40))                    # un cuadro chico y descentrado
    out = emoji._normalize(glyph, 320)
    box = out.getchannel("A").getbbox()
    assert out.size == (320, 320) and abs(box[0] - (320 - box[2])) <= 1 and abs(box[1] - (320 - box[3])) <= 1
    assert box[2] - box[0] == pytest.approx(320 * style.EMOJI_FILL, abs=2)
    assert emoji._normalize(Image.new("RGBA", (10, 10), (0, 0, 0, 0)), 320) is None


@pytest.mark.skipif(not Path("C:/Windows/Fonts/seguiemj.ttf").exists(), reason="Segoe UI Emoji solo existe en Windows")
def test_pillow_rasteriza_un_emoji_a_color_con_la_fuente_de_windows():
    img = emoji._render_pillow("✅", 320)
    assert img is not None and img.size == (320, 320)
    r, g, b, a = img.getpixel((30, 160))                       # el cuadro verde del check, junto a su borde izquierdo
    assert a > 200 and g > r + 60 and g > b + 40


# --- exportacion --------------------------------------------------------------------------------------------------

def _export(tmp_path, item, size=(400, 300)):
    Image.new("RGB", size, (255, 255, 255)).save(tmp_path / "c.png")
    doc = AnnotationDoc(tmp_path / "c.png", size, [item], style_scale=1.0)
    export_png(doc, tmp_path / "o.png")
    return Image.open(tmp_path / "o.png").convert("RGB")


def test_el_sello_se_exporta_en_su_lugar_con_sombra_debajo(tmp_path):
    img = _export(tmp_path, E)
    assert img.getpixel((200, 150))[0] > 190 and img.getpixel((200, 150))[1] < 80          # la imagen (cuadro rojo)
    assert img.getpixel((200, 150 + int(style.EMOJI_SIZE) + 4)) != (255, 255, 255)          # sombra bajo el cuadro
    assert img.getpixel((200 + 90, 150)) == (255, 255, 255)                                  # y nada lejos
    sin = _export(tmp_path, replace(E, shadow=False))
    assert sin.getpixel((200, 150 + int(style.EMOJI_SIZE) + 4)) == (255, 255, 255)


def test_sin_imagen_el_sello_no_se_dibuja_y_la_exportacion_sigue(tmp_path):
    emoji.set_renderer(lambda c, p: None)
    img = _export(tmp_path, replace(E, shadow=False))
    assert img.getpixel((200, 150)) == (255, 255, 255)


def test_el_pintor_de_qt_dibuja_el_sello_igual_que_resvg(tmp_path):
    pytest.importorskip("PySide6")
    from PySide6.QtGui import QColor, QImage, QPainter

    from ui.annotate.painter import paint_primitives
    from ui.annotate.tab import pil_to_qimage
    from PySide6.QtWidgets import QApplication

    QApplication.instance() or QApplication([])
    svg_img = _export(tmp_path, E)
    qimg = QImage(400, 300, QImage.Format_RGB32)
    qimg.fill(QColor("white"))
    painter = QPainter(qimg)
    painter.setRenderHint(QPainter.Antialiasing)
    paint_primitives(painter, emoji_primitives(E, 1.0), {k: pil_to_qimage(v) for k, v in emoji.emoji_images([E]).items()})
    painter.end()
    for pt in ((200, 150), (200, 150 + 28), (200, 150 + 40), (160, 150), (100, 150)):
        a, b = svg_img.getpixel(pt), QColor(qimg.pixel(*pt))
        assert max(abs(a[0] - b.red()), abs(a[1] - b.green()), abs(a[2] - b.blue())) <= 40, pt


# --- controlador, selector y panel --------------------------------------------------------------------------------

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication

from ui.annotate.controller import STICKY_TOOLS, Tool
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtTest import QTest
from ui.annotate.emoji_picker import SETTLE_MS, EmojiPicker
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


def _click(canvas, pt):
    pos = canvas.image_to_view(pt)
    for kind, buttons, button in ((QEvent.MouseButtonPress, Qt.LeftButton, Qt.LeftButton),
                                  (QEvent.MouseButtonRelease, Qt.NoButton, Qt.LeftButton)):
        QApplication.sendEvent(canvas, QMouseEvent(kind, pos, pos, button, buttons, Qt.NoModifier))


def test_la_herramienta_emoji_existe_y_se_queda_activa(tab):
    assert Tool.EMOJI in tab.tool_buttons and Tool.EMOJI in STICKY_TOOLS
    assert tab.tool_buttons[Tool.EMOJI].isEnabled()


def test_elegir_en_el_selector_activa_la_herramienta_y_el_clic_coloca_el_sello(tab):
    tab.emoji_picker.chosen.emit("👍")
    assert tab.controller.tool is Tool.EMOJI and tab.controller.emoji_char == "👍"
    assert "👍" in tab.tool_buttons[Tool.EMOJI].text()
    _click(tab.canvas, (300.0, 200.0))
    sello = tab.controller.selected_item()
    assert isinstance(sello, Emoji) and sello.char == "👍" and sello.center == pytest.approx((300.0, 200.0), abs=1.5)
    assert tab.controller.tool is Tool.EMOJI                       # sigue activa: otro clic, otro sello
    _click(tab.canvas, (500.0, 300.0))
    assert [i.char for i in tab.doc.items if isinstance(i, Emoji)] == ["👍", "👍"]


def test_set_emoji_toma_solo_el_primero_y_rechaza_lo_que_no_es_emoji(tab):
    assert tab.controller.set_emoji("  🔥 y mas 🔥") and tab.controller.emoji_char == "🔥"
    assert not tab.controller.set_emoji("   ") and not tab.controller.set_emoji("solo texto") and tab.controller.emoji_char == "🔥"


def test_el_selector_emite_la_rejilla_y_lo_escrito(qapp):
    picker = EmojiPicker()
    vistos = []
    picker.chosen.connect(vistos.append)
    picker.buttons["✅"].click()
    picker.custom.setText("🐍 python")
    picker.custom.returnPressed.emit()
    picker.custom.setText("sin emoji")
    picker.custom.returnPressed.emit()
    assert vistos == ["✅", "🐍"]                                  # lo que no trae emoji no elige nada


def test_el_panel_invierte_el_emoji_y_el_asa_del_lienzo_tambien(tab):
    tab.controller.set_emoji("👀")
    tab.controller.set_tool(Tool.EMOJI)
    _click(tab.canvas, (300.0, 200.0))
    tab.tool_buttons[Tool.SELECT].click()
    sello = tab.controller.selected_item()
    p = tab.panel
    assert not sello.flip and not p._emoji_flip.isChecked()
    p._emoji_flip.setChecked(True)
    assert tab.controller.selected_item().flip is True
    tab.controller.undo()
    assert tab.controller.selected_item().flip is False and not p._emoji_flip.isChecked()
    sello = tab.controller.selected_item()
    handle = edit.item_handles(sello, scale=tab.controller.scale())[edit.Handle.FLIP]
    _drag = ((QEvent.MouseButtonPress, handle, Qt.LeftButton, Qt.LeftButton),
             (QEvent.MouseMove, (sello.center[0] + 10.0, sello.center[1]), Qt.LeftButton, Qt.NoButton),
             (QEvent.MouseButtonRelease, (sello.center[0] + 10.0, sello.center[1]), Qt.NoButton, Qt.LeftButton))
    for kind, pt, buttons, button in _drag:
        pos = tab.canvas.image_to_view(pt)
        QApplication.sendEvent(tab.canvas, QMouseEvent(kind, pos, pos, button, buttons, Qt.NoModifier))
    assert tab.controller.selected_item().flip is True and p._emoji_flip.isChecked()
    tab.controller.undo()
    assert tab.controller.selected_item().flip is False


def test_el_panel_edita_emoji_tamano_y_sombra(tab):
    tab.controller.set_emoji("⭐")
    tab.controller.set_tool(Tool.EMOJI)
    _click(tab.canvas, (300.0, 200.0))
    p = tab.panel
    assert p._emoji_button.text() == "⭐" and p._emoji_shadow.isChecked() and p._emoji_shadow_strength.isVisibleTo(p)
    p._on_emoji_chosen("🔥")
    p._emoji_size.setValue(40.0)
    p._emoji_shadow_strength.setValue(150)
    s = tab.controller.selected_item()
    assert (s.char, s.size, s.shadow_strength) == ("🔥", 40.0, 1.5)
    p._emoji_shadow.setChecked(False)
    assert not tab.controller.selected_item().shadow and not p._emoji_shadow_strength.isVisibleTo(p)
    tab.controller.undo()
    assert tab.controller.selected_item().shadow


def test_las_capas_ordenan_sellos_con_iconos_y_flechas(tab):
    from core.annotate.layers import Order, layer_of, reorder
    from core.annotate.model import Icon
    items = [E, Icon("i1", (10.0, 10.0)), replace(E, id="e2")]
    assert layer_of(E) == "annotation"
    assert [i.id for i in reorder(items, {"e1"}, Order.FRONT)] == ["i1", "e2", "e1"]


@pytest.mark.parametrize("char", ["👍🏽", "❤️", "👨‍👩‍👧", "🏳️‍🌈", "🇲🇽"])
def test_un_emoji_compuesto_que_llega_caracter_por_caracter_no_se_corta(qapp, char):
    picker = EmojiPicker()
    vistos = []
    picker.chosen.connect(vistos.append)
    for code_point in char:     # asi lo entrega el panel de emojis de Windows: una pulsacion por caracter
        QApplication.sendEvent(picker.custom, QKeyEvent(QEvent.KeyPress, 0, Qt.NoModifier, code_point))
        QApplication.processEvents()
    assert vistos == []                                  # todavia no elige: puede faltar parte
    QTest.qWait(SETTLE_MS + 150)
    assert vistos == [char] and picker.custom.text() == ""
