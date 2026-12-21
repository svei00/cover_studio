"""Cover Studio sin ventana: un JSON de entrada, un PNG de salida (lo usa reel_studio).

    .venv\\Scripts\\python cover_cli.py spec.json

Usa solo `core/` (sin Qt), con los mismos pasos que el boton Generar de la interfaz: preset ->
titulo en lineas -> subtitulo -> SVG -> resvg. Claves del JSON (todas opcionales salvo `out`):

    out          ruta del PNG
    width,height tamano del lienzo (por defecto el del preset)
    preset       ruta de un preset .json (por defecto presets/default.json)
    config       cambios sobre el preset, con los nombres de CoverConfig (band_opacity, font_size, ...)
    title        titulo; un salto de linea (\\n) fija las lineas, si no se reparte solo
    subtitle     subtitulo (franja redondeada)
    normalize_title  true = el Title Case del programa (por defecto false: el texto tal cual)
    photo        foto de fondo; sin foto y con `transparent` el fondo queda transparente
    transparent  true = sin fondo (solo banda, acento, textos)
    font_files   archivos de letra para resvg (p. ej. Gelasio.ttf); la primera sirve tambien para medir
    extras       dibujos encima: {"type": "image", path, x, y, width|height}
                 y {"type": "text", x, y, size, anchor, weight, letter_spacing, runs: [{text, color}]}
    svg          si se da, guarda tambien el SVG
"""

from __future__ import annotations

import base64
import json
import mimetypes
import sys
from pathlib import Path

import resvg_py
from PIL import ImageFont

from core.geometry import (
    CanvasSize,
    GeometryError,
    build_svg,
    compute_band_geometry,
    compute_subtitle_layout,
    escape_xml,
)
from core.presets import config_from_dict
from core.text_metrics import REFERENCE_SIZE, pillow_measure_fn
from core.text_utils import MeasureFn, normalize_title, wrap_title

ROOT = Path(__file__).resolve().parent
MIN_FONT = 24.0
GREY_BACKGROUND = '#6E6E6E"/>'


def _file_measure(font_file: str, bold: bool) -> MeasureFn:
    """Medida con un archivo de letra concreto (si es variable, con el peso pedido)."""
    font = ImageFont.truetype(font_file, REFERENCE_SIZE)
    try:
        font.set_variation_by_name("Bold" if bold else "Regular")
    except (OSError, AttributeError):
        pass

    def measure(text: str, size: float) -> float:
        return float(font.getlength(text)) * size / REFERENCE_SIZE if text else 0.0

    return measure


def _lines_for(title: str, measure: MeasureFn, config, max_width: float, max_height: float) -> tuple[list[str], float]:
    """(lineas, tamano de letra) del titulo: con saltos fijos o repartido en `max_lines`."""
    if "\n" not in title:
        result = wrap_title(title, measure, max_width, config.font_size, max_lines=config.max_lines,
                            auto_fit=config.auto_fit_font, min_font_size=MIN_FONT)
        return list(result.lines), _fit_height(len(result.lines), result.font_size, max_height, config)
    lines = [line.strip() for line in title.splitlines() if line.strip()]
    if not lines:
        raise GeometryError("El titulo esta vacio")
    size = config.font_size
    while size > MIN_FONT and max(measure(line, size) for line in lines) > max_width and config.auto_fit_font:
        size -= 2.0
    return lines, _fit_height(len(lines), size, max_height, config)


def _fit_height(count: int, size: float, max_height: float, config) -> float:
    """Smaller letter until `count` lines (line height 1.2) fit in `max_height`."""
    while config.auto_fit_font and size > MIN_FONT and count * 1.2 * size > max_height:
        size -= 2.0
    return size


def _data_uri(path: Path) -> str:
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def _image_extra(extra: dict) -> str:
    path = Path(extra["path"])
    if not path.is_file():
        raise GeometryError(f"No existe la imagen {path}")
    size = ""
    if "width" in extra:
        size += f' width="{extra["width"]}"'
    if "height" in extra:
        size += f' height="{extra["height"]}"'
    return (f'<image x="{extra.get("x", 0)}" y="{extra.get("y", 0)}"{size} '
            f'preserveAspectRatio="xMinYMin meet" xlink:href="{_data_uri(path)}"/>')


def _text_extra(extra: dict, default_family: str) -> str:
    runs = extra.get("runs") or [{"text": extra.get("text", ""), "color": extra.get("color", "#FFFFFF")}]
    spans = "".join(f'<tspan fill="{run.get("color", "#FFFFFF")}">{escape_xml(run["text"])}</tspan>' for run in runs)
    return (f'<text x="{extra.get("x", 0)}" y="{extra.get("y", 0)}" text-anchor="{extra.get("anchor", "start")}" '
            f'font-family="{escape_xml(extra.get("font_family", default_family))}" font-size="{extra.get("size", 32)}" '
            f'font-weight="{extra.get("weight", "bold")}" letter-spacing="{extra.get("letter_spacing", 0)}">{spans}</text>')


def build(spec: dict) -> tuple[str, int, int, list[str]]:
    """(svg, ancho, alto, archivos de letra) de la portada descrita por `spec`."""
    preset = Path(spec["preset"]) if spec.get("preset") else ROOT / "presets" / "default.json"
    data = json.loads(preset.read_text(encoding="utf-8"))
    data.update(spec.get("config", {}))
    if "width" in spec or "height" in spec:
        base = data.get("canvas") or {"width": 1920, "height": 1080}
        data["canvas"] = {"width": int(spec.get("width", base["width"])), "height": int(spec.get("height", base["height"]))}
    config = config_from_dict(data)
    canvas: CanvasSize = config.canvas

    font_files = [str(Path(p)) for p in spec.get("font_files", [])]
    bold = config.font_weight.value != "normal"
    measure = _file_measure(font_files[0], bold) if font_files else pillow_measure_fn(config.font_family, bold)

    title = spec.get("title", "")
    if spec.get("normalize_title"):
        title = normalize_title(title)
    band = compute_band_geometry(config)
    lines, size = _lines_for(title, measure, config, max(1.0, band.width - 2 * config.inner_margin),
                            max(1.0, band.height - 24.0))
    photo = Path(spec["photo"]) if spec.get("photo") else None
    if photo is not None and not photo.is_file():
        raise GeometryError(f"No existe la foto {photo}")
    subtitle = compute_subtitle_layout(config, spec.get("subtitle", ""), measure)
    svg = build_svg(config, lines=lines, font_size=size, photo_path=photo, subtitle=subtitle)

    if photo is None and spec.get("transparent"):
        marker = f'<rect x="0" y="0" width="{canvas.width}" height="{canvas.height}" fill="{GREY_BACKGROUND}'
        start = svg.index(marker)
        svg = svg[:start] + svg[start + len(marker):].lstrip("\n")
    drawn = []
    for extra in spec.get("extras", []):
        kind = extra.get("type")
        if kind == "image":
            drawn.append(_image_extra(extra))
        elif kind == "text":
            drawn.append(_text_extra(extra, config.font_family))
        else:
            raise GeometryError(f"Tipo de extra desconocido: {kind!r}")
    if drawn:
        svg = svg.replace("</svg>", "\n".join(drawn) + "\n</svg>")
    return svg, canvas.width, canvas.height, font_files


def render(spec: dict) -> Path:
    svg, width, height, font_files = build(spec)
    out = Path(spec["out"])
    out.parent.mkdir(parents=True, exist_ok=True)
    options: dict = {"font_files": font_files} if font_files else {}
    try:
        png = resvg_py.svg_to_bytes(svg_string=svg, width=width, height=height, **options)
    except ValueError as exc:
        raise GeometryError(f"No se pudo rasterizar el SVG: {exc}") from exc
    out.write_bytes(png)
    if spec.get("svg"):
        Path(spec["svg"]).write_text(svg, encoding="utf-8")
    return out


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("uso: python cover_cli.py spec.json", file=sys.stderr)
        return 2
    try:
        spec = json.loads(Path(args[0]).read_text(encoding="utf-8"))
        print(render(spec))
    except (OSError, ValueError, KeyError, GeometryError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
