"""Emojis como sellos: el proyecto guarda el CARACTER y aqui se rasteriza a una imagen RGBA cuadrada (con el color de la fuente del
sistema: Segoe UI Emoji en Windows). Se dibuja como imagen en pantalla y en la exportacion, y se cachea por caracter.

Rasterizar: primero Qt (es lo que ve el usuario en Win + . y en otras apps: DirectWrite, con el estilo 3D de Windows 11), y si no hay
aplicacion Qt con pantalla real (exportacion sin ventana, pruebas) Pillow con el archivo de la fuente. Si ninguna puede, no hay imagen
y el sello simplemente no se dibuja (el resto de la exportacion sigue). `set_renderer` permite a las pruebas poner uno propio."""

from __future__ import annotations

import io
from collections.abc import Callable, Sequence
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from core.annotate import style
from core.annotate.model import Annotation, Emoji

Renderer = Callable[[str, int], Image.Image | None]

_cache: dict[tuple[str, int], Image.Image | None] = {}
_mirrored: dict[int, Image.Image] = {}   # espejo horizontal de una imagen ya rasterizada (cacheada por id del original)
_override: Renderer | None = None

# Emojis que ofrece el selector (los utiles al anotar capturas); el usuario puede pegar cualquier otro.
CURATED: dict[str, tuple[str, ...]] = {
    "Marcas": ("✅", "❌", "⚠️", "❗", "❓", "✔️", "✖️", "➕", "➖", "⛔", "🚫", "⭐", "🔥", "💡", "🎯", "🏆"),
    "Manos y caras": ("👍", "👎", "👏", "🙌", "🙏", "💪", "👀", "👉", "👆", "😀", "😅", "🤔", "😎", "😮", "😱", "😡"),
    "Flechas": ("➡️", "⬅️", "⬆️", "⬇️", "↗️", "↘️", "↩️", "🔄", "🔁", "▶️", "⏩", "🔝"),
    "Oficina": ("📌", "📎", "📝", "📊", "📈", "📉", "📁", "📅", "💰", "🧾", "⏰", "💻", "🔒", "🔓", "🔑", "🚀"),
    "Colores": ("🔴", "🟠", "🟡", "🟢", "🔵", "🟣", "❤️", "💙", "💚", "💛"),
}

_VS16, _KEYCAP, _ZWJ = "\ufe0f", "\u20e3", "\u200d"


def _is_modifier(ch: str) -> bool:
    cp = ord(ch)
    return 0x1F3FB <= cp <= 0x1F3FF or 0xE0020 <= cp <= 0xE007F or ch in (_VS16, _KEYCAP)


_RANGES = ((0x1F000, 0x1FAFF), (0x2600, 0x27BF), (0x2300, 0x23FF), (0x2B00, 0x2BFF), (0x2190, 0x21FF), (0x2900, 0x297F),
           (0x25A0, 0x25FF), (0x2460, 0x24FF))
_SINGLES = frozenset({0x203C, 0x2049, 0x2139, 0x3030, 0x303D, 0x3297, 0x3299})   # sin (c) (R) ni TM: escritos a mano no son sellos
_NEEDS_VS16 = frozenset({0x00A9, 0x00AE, 0x2122})   # (c) (R) TM solo cuentan cuando vienen como emoji (con VS16)


def _starts_emoji(chars: Sequence[str], i: int) -> bool:
    """True si en `chars[i]` empieza un emoji: un simbolo de los rangos de emoji, o un digito, # o * que forman una tecla (1 + VS16 + keycap)."""
    ch = chars[i]
    cp = ord(ch)
    if cp in _SINGLES or any(lo <= cp <= hi for lo, hi in _RANGES):
        return True
    if cp in _NEEDS_VS16:
        return chars[i + 1:i + 2] == [_VS16]
    if ch in "0123456789#*":
        rest = chars[i + 1:i + 3]
        return bool(rest) and (rest[0] == _KEYCAP or (rest[0] == _VS16 and len(rest) > 1 and rest[1] == _KEYCAP))
    return False


def first_emoji(text: str) -> str:
    """El primer emoji de `text` (con sus modificadores, uniones ZWJ y banderas), o "" si no hay ninguno. Lo que escribe o pega el
    usuario puede traer texto, espacios o varios emojis: se queda con el primero que aparece."""
    chars = [c for c in text if not c.isspace()]
    start = next((i for i in range(len(chars)) if _starts_emoji(chars, i)), None)
    if start is None:
        return ""
    out = chars[start]
    i = start + 1
    if 0x1F1E6 <= ord(out) <= 0x1F1FF and i < len(chars) and 0x1F1E6 <= ord(chars[i]) <= 0x1F1FF:
        return out + chars[i]                                                  # bandera: dos indicadores regionales
    while i < len(chars):
        c = chars[i]
        if _is_modifier(c):
            out += c
        elif c == _ZWJ and i + 1 < len(chars):
            out += c + chars[i + 1]
            i += 1
        else:
            break
        i += 1
    return out


def set_renderer(renderer: Renderer | None) -> None:
    """Pone (o quita, con None) el rasterizador y vacia la cache: para las pruebas."""
    global _override
    _override = renderer
    _cache.clear()
    _mirrored.clear()


def _normalize(img: Image.Image, px: int) -> Image.Image | None:
    """Recorta lo transparente y lo centra en un cuadrado de `px`, con un pequeno margen: asi todos los emojis llenan el mismo
    espacio sea cual sea el hueco que deje la fuente alrededor del glifo."""
    box = img.getchannel("A").getbbox()
    if box is None:
        return None
    glyph = img.crop(box)
    fit = px * style.EMOJI_FILL
    k = min(fit / glyph.width, fit / glyph.height)
    glyph = glyph.resize((max(1, round(glyph.width * k)), max(1, round(glyph.height * k))), Image.LANCZOS)
    out = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    out.alpha_composite(glyph, ((px - glyph.width) // 2, (px - glyph.height) // 2))
    return out


def _render_qt(char: str, px: int) -> Image.Image | None:
    try:
        from PySide6.QtCore import QRect, Qt
        from PySide6.QtGui import QFont, QGuiApplication, QImage, QPainter
    except ImportError:
        return None
    if QGuiApplication.instance() is None or QGuiApplication.platformName() in ("offscreen", "minimal"):
        return None                                           # sin pantalla real no hay fuentes de emoji
    side = px * 2
    canvas = QImage(side, side, QImage.Format_ARGB32_Premultiplied)
    canvas.fill(0)
    painter = QPainter(canvas)
    painter.setRenderHint(QPainter.TextAntialiasing)
    font = QFont()
    font.setFamilies(["Segoe UI Emoji", "Apple Color Emoji", "Noto Color Emoji"])
    font.setPixelSize(round(side * 0.6))
    painter.setFont(font)
    painter.drawText(QRect(0, 0, side, side), Qt.AlignCenter, char)
    painter.end()
    straight = canvas.convertToFormat(QImage.Format_RGBA8888)
    img = Image.frombuffer("RGBA", (side, side), bytes(straight.constBits()), "raw", "RGBA", straight.bytesPerLine(), 1)
    return _normalize(img, px)


_FONT_FILES = ("seguiemj.ttf", "NotoColorEmoji.ttf", "Apple Color Emoji.ttc", "/System/Library/Fonts/Apple Color Emoji.ttc",
               "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf")


def _render_pillow(char: str, px: int) -> Image.Image | None:
    for name in _FONT_FILES:
        try:
            font = ImageFont.truetype(name, 109 if "Noto" in name or "Apple" in name else 160)
        except OSError:
            continue
        canvas = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
        try:
            ImageDraw.Draw(canvas).text((60, 60), char, font=font, embedded_color=True)
        except (OSError, ValueError):
            continue
        return _normalize(canvas, px)
    return None


def render_emoji(char: str, px: int = style.EMOJI_RENDER_PX) -> Image.Image | None:
    """Imagen RGBA cuadrada del emoji, o None si no se pudo rasterizar. Se cachea por (caracter, tamano)."""
    key = (char, px)
    if key not in _cache:
        renderer = _override or (lambda c, p: _render_qt(c, p) or _render_pillow(c, p))
        try:
            _cache[key] = renderer(char, px)
        except Exception:                                     # una fuente rara no debe tumbar el dibujado ni la exportacion
            _cache[key] = None
    return _cache[key]


def render_shadow(char: str, strength: float = 1.0) -> Image.Image | None:
    """Sombra del emoji: su propia silueta desenfocada, en negro translucido (como la sombra flotante de Windows). La imagen es mas
    grande que el emoji (`EMOJI_SHADOW_PAD` por cada lado) porque el desenfoque se sale del glifo. Cacheada por (caracter, intensidad)."""
    key = (f"shadow:{char}", round(strength * 100))
    if key not in _cache:
        base = render_emoji(char)
        if base is None:
            _cache[key] = None
        else:
            side = base.width
            pad = round(side * style.EMOJI_SHADOW_PAD)
            alpha = Image.new("L", (side + 2 * pad, side + 2 * pad), 0)
            alpha.paste(base.getchannel("A"), (pad, pad))
            alpha = alpha.filter(ImageFilter.GaussianBlur(side * style.EMOJI_SHADOW_BLUR))
            k = style.EMOJI_SHADOW_OPACITY * strength
            out = Image.new("RGBA", alpha.size, (0, 0, 0, 0))
            out.putalpha(alpha.point(lambda v: min(255, round(v * k))))
            _cache[key] = out
    return _cache[key]


def shadow_key(e: Emoji) -> str:
    return f"emoji-{e.id}-shadow"


def image_key(e: Emoji) -> str:
    """Clave con la que la primitiva del sello pide su imagen (la misma que usan el pintor de Qt y el SVG para los recortes)."""
    return f"emoji-{e.id}"


def _mirror(img: Image.Image) -> Image.Image:
    """Copia en espejo horizontal, cacheada por id del original (las imagenes base ya viven en `_cache`)."""
    out = _mirrored.get(id(img))
    if out is None:
        out = img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        _mirrored[id(img)] = out
    return out


def emoji_images(items: Sequence[Annotation]) -> dict[str, Image.Image]:
    """Imagen de cada sello del documento, por `image_key`: se mezcla con los recortes de las lupas al dibujar. Con
    `flip` va en espejo horizontal (tambien su sombra)."""
    out: dict[str, Image.Image] = {}
    for item in items:
        if isinstance(item, Emoji) and (img := render_emoji(item.char)) is not None:
            out[image_key(item)] = _mirror(img) if item.flip else img
            if item.shadow and (shadow := render_shadow(item.char, item.shadow_strength)) is not None:
                out[shadow_key(item)] = _mirror(shadow) if item.flip else shadow
    return out


def to_png_bytes(img: Image.Image) -> bytes:
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()
