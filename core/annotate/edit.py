"""Logica pura de edicion: hit-testing, asas de redimensionado, mover y
redimensionar. Sin Qt, para poder testear la interaccion sin ventana. Todas las
coordenadas estan en pixeles de la imagen fuente; `tol` es la tolerancia de
clic ya convertida a esos pixeles."""

from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import replace
from enum import Enum

from core.annotate import bracket as bracket_geometry
from core.annotate import freehand, lens, style
from core.annotate.model import (
    Annotation,
    Arrow,
    Bracket,
    ConnectorRoute,
    Highlight,
    Emoji,
    Icon,
    ImageOverlay,
    Magnifier,
    Marker,
    MarkerShape,
    Rect,
    Redaction,
    Spotlight,
    StepBadge,
    StepNumbering,
    StepShape,
    Stroke,
    TextLabel,
)
from core.annotate.primitives import (
    OVAL_SHAPES, arrow_path, bracket_tip_item, curve_apex, label_box, marker_angle, marker_arrow_path, marker_box,
    marker_outline_box, marker_route_arrow, rotate_point, step_extent, stroke_curve,
)

Point = tuple[float, float]


class Handle(str, Enum):
    NW = "nw"
    N = "n"
    NE = "ne"
    E = "e"
    SE = "se"
    S = "s"
    SW = "sw"
    W = "w"
    START = "start"
    END = "end"
    LENS = "lens"
    CONN_START = "conn_start"   # extremo del conector de la lupa que toca el origen
    CONN_END = "conn_end"       # el que toca el lente
    MID = "mid"                 # tramo del medio de una flecha en Z: arrastrarlo lo desplaza a lo largo del recorrido
    FLIP = "flip"               # emoji: asa lateral que lo invierte en espejo al cruzarlo al otro lado del centro
    ROTATE = "rotate"           # marco ovalado: asa sobre el que lo gira


MID_SNAP = 0.03   # al soltar el tramo del medio a menos de esto del centro (de 0 a 1) se queda justo en el centro
FLIP_HANDLE_GAP = 12.0   # px (a escala 1) entre el borde del emoji y su asa de invertir
ROTATE_HANDLE_GAP = 26.0   # px (a escala 1) entre el borde del ovalo y su asa de girar
ROTATE_SNAP_STEP, ROTATE_SNAP = 45.0, 4.0   # al soltar a menos de 4 grados de un multiplo de 45 se queda en el
_RING = (Handle.N, Handle.NE, Handle.E, Handle.SE, Handle.S, Handle.SW, Handle.W, Handle.NW)

CONNECTOR_HANDLE_CLEARANCE = 12.0   # px de la imagen: un asa lateral del origen tan cerca de un extremo del conector le cede el lugar

_WEST = (Handle.NW, Handle.W, Handle.SW)
_EAST = (Handle.NE, Handle.E, Handle.SE)
_NORTH = (Handle.NW, Handle.N, Handle.NE)
_SOUTH = (Handle.SW, Handle.S, Handle.SE)


def new_id(items: Sequence[Annotation], prefix: str = "a") -> str:
    """Id unico dentro del documento: a1, a2, ..."""
    used = [int(m.group(1)) for i in items if (m := re.fullmatch(rf"{prefix}(\d+)", i.id))]
    return f"{prefix}{max(used, default=0) + 1}"


def next_step_number(items: Sequence[Annotation], numbering: StepNumbering = StepNumbering.NUMBER) -> int:
    """El siguiente de la serie: cada numeracion (1, A, I...) cuenta por separado."""
    return max((i.number for i in items if isinstance(i, StepBadge) and i.numbering is numbering), default=0) + 1


def last_step_numbering(items: Sequence[Annotation]) -> StepNumbering:
    """La numeracion del paso mas reciente (el de id mas alto, no el de mas arriba): un paso nuevo sigue esa serie."""
    steps = [i for i in items if isinstance(i, StepBadge)]
    if not steps:
        return StepNumbering.NUMBER
    return max(reversed(steps), key=lambda s: int(m.group()) if (m := re.search(r"\d+$", s.id)) else 0).numbering


def duplicate_items(items: Sequence[Annotation], selected: Sequence[Annotation], offset: float) -> list[Annotation]:
    """Copias de `selected` (en su orden de apilado) corridas `offset` px abajo y a la derecha, con ids nuevos; un paso toma el
    numero siguiente. El foco no se duplica: solo hay uno por captura. `items` son todas las del documento."""
    chosen = {i.id for i in selected}
    everything = list(items)
    copies: list[Annotation] = []
    for item in items:
        if item.id not in chosen or isinstance(item, Spotlight):
            continue
        changes: dict = {"id": new_id(everything)}
        if isinstance(item, StepBadge):
            changes["number"] = next_step_number(everything, item.numbering)
        copy = move_item(replace(item, **changes), offset, offset)
        everything.append(copy)
        copies.append(copy)
    return copies


def find_index(items: Sequence[Annotation], item_id: str) -> int | None:
    for index, item in enumerate(items):
        if item.id == item_id:
            return index
    return None


def clamp_point(point: Point, size: tuple[int, int]) -> Point:
    return min(max(0.0, point[0]), float(size[0])), min(max(0.0, point[1]), float(size[1]))


def distance_to_segment(p: Point, a: Point, b: Point) -> float:
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    length_sq = dx * dx + dy * dy
    if length_sq == 0:
        return math.hypot(p[0] - ax, p[1] - ay)
    t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / length_sq))
    return math.hypot(p[0] - (ax + t * dx), p[1] - (ay + t * dy))


def _contains(rect: Rect, p: Point) -> bool:
    return rect.x <= p[0] <= rect.right and rect.y <= p[1] <= rect.bottom


def _ellipse_contains(rect: Rect, p: Point, margin: float = 0.0) -> bool:
    """Si el punto cae dentro del ovalo inscrito en `rect` (crecido o encogido `margin` px)."""
    cx, cy = rect.center
    rx, ry = rect.w / 2 + margin, rect.h / 2 + margin
    if rx <= 0 or ry <= 0:
        return False
    return ((p[0] - cx) / rx) ** 2 + ((p[1] - cy) / ry) ** 2 <= 1.0


# --------------------------------------------------------------------------
# Hit-testing
# --------------------------------------------------------------------------

Arrows = Mapping[str, tuple[Point, Point]]   # id de marcador -> (inicio, punta) de su flecha


def _distance_to_path(p: Point, path: Sequence[Point]) -> float:
    """Distancia del punto a un camino de varios tramos (el de una flecha con codo o curva)."""
    return min(distance_to_segment(p, a, b) for a, b in zip(path, path[1:]))


def _local(m: Marker, p: Point) -> Point:
    """El punto visto desde el marco sin girar: asi las pruebas de forma son las de siempre."""
    return rotate_point(p, m.rect.center, -marker_angle(m))


def cursor_handle(item: Annotation, handle: Handle) -> Handle:
    """El asa que dice que cursor mostrar: en un marco girado, la de la direccion hacia donde de verdad quedo."""
    if isinstance(item, Marker) and handle in _RING and (angle := marker_angle(item)):
        return _RING[(_RING.index(handle) + round(angle / 45.0)) % 8]
    return handle


def hit_item(
    item: Annotation, p: Point, tol: float, scale: float, arrows: Arrows | None = None
) -> bool:
    if isinstance(item, Marker):
        arrow = (arrows or {}).get(item.id)
        if arrow is not None and _distance_to_path(p, marker_arrow_path(item, *arrow)) <= tol:
            return True   # la flecha del marcador tambien cuenta
        box = marker_box(item)
        p = _local(item, p)
        if item.shape is MarkerShape.RECT:
            outer = box.inflate(tol)
            inner = box.inflate(-tol)
            if box.w <= 2 * tol or box.h <= 2 * tol:
                return _contains(outer, p)
            return _contains(outer, p) and not _contains(inner, p)
        if box.w <= 2 * tol or box.h <= 2 * tol:
            return _ellipse_contains(box, p, tol)
        return _ellipse_contains(box, p, tol) and not _ellipse_contains(box, p, -tol)
    if isinstance(item, Redaction):
        return _contains(item.rect.inflate(tol), p)
    if isinstance(item, Spotlight):
        # solo el borde de la zona: el interior (y todo el fondo) deja pasar el clic a lo que hay debajo
        r = item.rect
        if r.w <= 2 * tol or r.h <= 2 * tol:
            return _contains(r.inflate(tol), p)
        return _contains(r.inflate(tol), p) and not _contains(r.inflate(-tol), p)
    if isinstance(item, ImageOverlay):
        return _contains(item.rect.inflate(tol / 2), p)
    if isinstance(item, Highlight):
        return _contains(item.rect.inflate(tol / 2), p)
    if isinstance(item, Stroke):
        return freehand.distance_to_polyline(p, stroke_curve(item)) <= item.width * scale / 2 + tol
    if isinstance(item, Arrow):
        path = arrow_path(item)
        return any(distance_to_segment(p, a, b) <= tol for a, b in zip(path, path[1:]))
    if isinstance(item, Bracket):
        reach = tol + item.width * scale / 2
        if any(distance_to_segment(p, a, b) <= reach for path in bracket_geometry.outline_paths(item) for a, b in zip(path, path[1:])):
            return True
        tip = bracket_tip_item(item, scale)                       # tambien se selecciona por su texto o su icono
        if isinstance(tip, TextLabel):
            return _contains(label_box(tip, scale).inflate(tol / 2), p)
        if isinstance(tip, Icon):
            return math.hypot(p[0] - tip.center[0], p[1] - tip.center[1]) <= tip.size * scale + tol
        return False
    if isinstance(item, StepBadge):
        dx, dy = abs(p[0] - item.center[0]), abs(p[1] - item.center[1])
        reach = step_extent(item, scale) + tol / 2
        if item.shape is StepShape.CIRCLE:
            return math.hypot(dx, dy) <= reach
        if item.shape is StepShape.DIAMOND:
            return dx + dy <= reach
        return dx <= reach and dy <= reach
    if isinstance(item, Icon):
        return math.hypot(p[0] - item.center[0], p[1] - item.center[1]) <= item.size * scale + tol / 2
    if isinstance(item, Emoji):
        return _contains(Rect(item.center[0] - item.size * scale, item.center[1] - item.size * scale,
                              2 * item.size * scale, 2 * item.size * scale).inflate(tol / 2), p)
    if isinstance(item, TextLabel):
        return _contains(label_box(item, scale).inflate(tol / 2), p)
    if isinstance(item, Magnifier):
        return hit_lens_part(item, p, tol) is not None
    return False


def hit_lens_part(m: Magnifier, p: Point, tol: float) -> str | None:
    """Que parte de la lupa esta bajo el punto: 'lens' (el cuerpo del lente, gana si
    se solapan), 'source' (el borde de la zona de origen) o 'connector' (la linea que los une)."""
    if lens.contains_in_lens(m, p):
        return "lens"
    if lens.near_source_border(m, p, tol):
        return "source"
    if any(distance_to_segment(p, a, b) <= tol for a, b in lens.connector_segments(m)):
        return "connector"
    return None


def hit_test(
    items: Sequence[Annotation], p: Point, tol: float, scale: float, arrows: Arrows | None = None
) -> str | None:
    """Id de la anotacion mas arriba (la ultima dibujada) bajo el punto. Un marcador solo
    responde en su borde y su flecha (asi se puede seleccionar lo que hay DENTRO de el);
    si no hay nada mas bajo el punto, su interior tambien lo selecciona."""
    for item in reversed(items):
        if not isinstance(item, ImageOverlay) and hit_item(item, p, tol, scale, arrows):
            return item.id
    # las imagenes pegadas van DEBAJO de las anotaciones (se componen en el bitmap): solo cuentan si no hay otra cosa
    for item in reversed(items):
        if isinstance(item, ImageOverlay) and hit_item(item, p, tol, scale, arrows):
            return item.id
    for item in reversed(items):
        if isinstance(item, Marker):
            box = marker_box(item)
            inside = (_contains(box.inflate(tol), p) if item.shape is MarkerShape.RECT
                      else _ellipse_contains(box, _local(item, p), tol))
            if inside:
                return item.id
        elif isinstance(item, Spotlight) and _contains(item.rect.inflate(tol), p):
            return item.id
    return None


def rect_handles(r: Rect) -> dict[Handle, Point]:
    cx, cy = r.center
    return {
        Handle.NW: (r.x, r.y), Handle.N: (cx, r.y), Handle.NE: (r.right, r.y),
        Handle.E: (r.right, cy), Handle.SE: (r.right, r.bottom), Handle.S: (cx, r.bottom),
        Handle.SW: (r.x, r.bottom), Handle.W: (r.x, cy),
    }


def item_handles(item: Annotation, arrows: Arrows | None = None, scale: float = 1.0) -> dict[Handle, Point]:
    """Asas de redimensionado: 8 para rectangulos, 2 para flechas, para la lupa
    las 8 de su origen mas una (LENS) en la esquina del lente que cambia el zoom, y los dos extremos de su conector
    (CONN_START y CONN_END; donde coinciden con un asa lateral del origen, esta cede su lugar). Un marcador
    con flecha suma START (la cola) y END (la punta) de la flecha, que se pueden arrastrar."""
    if isinstance(item, Marker):
        handles = rect_handles(item.rect)
        if item.shape in OVAL_SHAPES:
            cx, cy = item.rect.center
            handles[Handle.ROTATE] = (cx, item.rect.y - ROTATE_HANDLE_GAP * scale)
            angle = marker_angle(item)
            handles = {h: rotate_point(pos, (cx, cy), angle) for h, pos in handles.items()}
        arrow = (arrows or {}).get(item.id)
        if arrow is not None:
            handles[Handle.START], handles[Handle.END] = arrow
            routed = marker_route_arrow(item, *arrow)
            if (mid := z_middle_handle(routed) or curve_middle_handle(routed)) is not None:
                handles[Handle.MID] = mid   # doblar la curva o mover el tramo del medio de la Z
        return handles
    if isinstance(item, (Redaction, Highlight, Spotlight, ImageOverlay)):
        return rect_handles(item.rect)
    if isinstance(item, Stroke):
        return rect_handles(_stroke_box(item)) if item.points else {}
    if isinstance(item, Magnifier):
        handles = rect_handles(lens.effective_source(item))
        box = lens.lens_rect(item)
        handles[Handle.LENS] = (box.right, box.bottom)
        anchors = lens.connector_anchors(item)
        if anchors is not None:
            for handle in [h for h, pos in handles.items() if h is not Handle.LENS and any(
                    math.hypot(pos[0] - a[0], pos[1] - a[1]) < CONNECTOR_HANDLE_CLEARANCE for a in anchors)]:
                del handles[handle]
            handles[Handle.CONN_START], handles[Handle.CONN_END] = anchors
        return handles
    if isinstance(item, Bracket):
        handles = {Handle.START: item.start, Handle.END: item.end}
        tip = bracket_geometry.tip_point(item)
        if tip is not None:
            handles[Handle.MID] = tip                                 # el pico: arrastrarlo cambia la profundidad y el lado
        return handles
    if isinstance(item, Arrow):
        handles = {Handle.START: item.start, Handle.END: item.end}
        mid = z_middle_handle(item) or curve_middle_handle(item)
        if mid is not None:
            handles[Handle.MID] = mid
        return handles
    if isinstance(item, Emoji):
        r = item.size * scale
        side = 1.0 if item.flip else -1.0   # el asa va del lado hacia donde mira el emoji
        return {Handle.FLIP: (item.center[0] + side * (r + FLIP_HANDLE_GAP * scale), item.center[1])}
    return {}


def z_middle_handle(a: Arrow) -> Point | None:
    """Donde esta el asa del tramo del medio de una flecha en Z (la mitad de ese tramo); None si no es Z o si no hay recorrido
    en el eje en que se desplaza (inicio y final a la misma x, o a la misma y si sale en vertical)."""
    if a.route is not ConnectorRoute.ELBOW or not a.elbow_z:
        return None
    (x1, y1), (x2, y2) = a.start, a.end
    if a.elbow_vertical_first:
        return None if y1 == y2 else ((x1 + x2) / 2, y1 + (y2 - y1) * a.elbow_split)
    return None if x1 == x2 else (x1 + (x2 - x1) * a.elbow_split, (y1 + y2) / 2)


def curve_middle_handle(a: Arrow) -> Point | None:
    """Donde esta el asa para doblar una flecha curva (la mitad del arco); None si no es curva o si start y end coinciden."""
    if a.route is not ConnectorRoute.CURVE or a.start == a.end:
        return None
    return curve_apex(a.start, a.end, a.curve_bend)


def hit_handle(item: Annotation, p: Point, tol: float, arrows: Arrows | None = None, scale: float = 1.0) -> Handle | None:
    """Asa bajo el punto; si hay varias cerca gana la mas cercana."""
    best: tuple[float, Handle] | None = None
    for handle, pos in item_handles(item, arrows, scale).items():
        d = math.hypot(p[0] - pos[0], p[1] - pos[1])
        if d <= tol and (best is None or d < best[0]):
            best = (d, handle)
    return best[1] if best else None


def _stroke_box(s: Stroke) -> Rect:
    """Caja de los puntos de control de un trazo (sin su grosor): de ella salen las asas de escalado."""
    x, y, w, h = freehand.bounding_box(s.points)
    return Rect(x, y, w, h)


def selection_rect(item: Annotation, scale: float) -> Rect:
    """Caja que se dibuja alrededor de la anotacion seleccionada."""
    if isinstance(item, Stroke):
        return _stroke_box(item).inflate(item.width * scale / 2) if item.points else Rect(0, 0, 0, 0)
    if isinstance(item, Marker) and marker_angle(item):
        return marker_outline_box(item)
    if isinstance(item, (Marker, Redaction, Highlight, Spotlight, ImageOverlay)):
        return item.rect
    if isinstance(item, Bracket):
        boxes = [Rect(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
                 for xs, ys in (zip(*path) for path in bracket_geometry.outline_paths(item))]
        if isinstance(tip := bracket_tip_item(item, scale), TextLabel):
            boxes.append(label_box(tip, scale))
        if not boxes:
            return Rect(item.start[0], item.start[1], 0.0, 0.0)
        x0, y0 = min(b.x for b in boxes), min(b.y for b in boxes)
        return Rect(x0, y0, max(b.right for b in boxes) - x0, max(b.bottom for b in boxes) - y0)
    if isinstance(item, Arrow):
        xs, ys = zip(*arrow_path(item))   # el recorrido, no solo los extremos: un arco se sale de la caja de inicio y fin
        return Rect(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
    if isinstance(item, StepBadge):
        r = step_extent(item, scale)
        return Rect(item.center[0] - r, item.center[1] - r, 2 * r, 2 * r)
    if isinstance(item, (Icon, Emoji)):
        r = item.size * scale
        return Rect(item.center[0] - r, item.center[1] - r, 2 * r, 2 * r)
    if isinstance(item, Magnifier):
        return lens.lens_rect(item)
    return label_box(item, scale)


def selection_rects(item: Annotation, scale: float) -> list[Rect]:
    """Cajas a dibujar: la lupa muestra su origen y su lente; el resto, una."""
    if isinstance(item, Magnifier):
        return [lens.effective_source(item), lens.lens_rect(item)]
    return [selection_rect(item, scale)]


# --------------------------------------------------------------------------
# Mover y redimensionar (devuelven una anotacion nueva; las originales son inmutables)
# --------------------------------------------------------------------------

def hit_marker_part(m: Marker, p: Point, tol: float, arrows: Arrows | None = None) -> str | None:
    """'arrow' si el punto esta sobre la flecha del marcador (mas cerca de ella que del borde del
    recuadro): arrastrar ahi mueve solo la flecha; None = el marcador completo."""
    arrow = (arrows or {}).get(m.id)
    if arrow is None:
        return None
    d_arrow = _distance_to_path(p, marker_arrow_path(m, *arrow))
    return "arrow" if d_arrow <= tol and d_arrow < _distance_to_marker_border(m, p) else None


def _distance_to_marker_border(m: Marker, p: Point) -> float:
    """Distancia del punto al contorno de la forma del marco (rectangulo, circulo u ovalo a mano, aproximado por su ovalo)."""
    box = marker_box(m)
    if m.shape is MarkerShape.RECT:
        return _distance_to_border(box, p)
    p = _local(m, p)
    cx, cy = box.center
    rx, ry = box.w / 2, box.h / 2
    if rx <= 0 or ry <= 0:
        return math.hypot(p[0] - cx, p[1] - cy)
    return abs(math.hypot((p[0] - cx) / rx, (p[1] - cy) / ry) - 1.0) * min(rx, ry)


def _distance_to_border(rect: Rect, p: Point) -> float:
    """Distancia del punto al contorno del rectangulo (dentro o fuera)."""
    dx = max(rect.x - p[0], 0.0, p[0] - rect.right)
    dy = max(rect.y - p[1], 0.0, p[1] - rect.bottom)
    if dx or dy:
        return math.hypot(dx, dy)
    return min(p[0] - rect.x, rect.right - p[0], p[1] - rect.y, rect.bottom - p[1])


def move_item(
    item: Annotation, dx: float, dy: float, part: str | None = None, arrows: Arrows | None = None
) -> Annotation:
    """part: para la lupa, 'lens' mueve el lente, 'source' el origen, otro valor mueve ambos; para
    un marcador, 'arrow' mueve solo su flecha (necesita `arrows` para saber donde esta) y otro
    valor mueve el marcador con su flecha."""
    if isinstance(item, Magnifier):
        s, c = item.source, item.lens_center
        moved_source = Rect(s.x + dx, s.y + dy, s.w, s.h)
        moved_center = (c[0] + dx, c[1] + dy)
        if part == "lens":
            return replace(item, lens_center=moved_center)
        if part == "source":
            return replace(item, source=moved_source)
        return replace(item, source=moved_source, lens_center=moved_center)
    if isinstance(item, Marker):
        if part == "arrow":
            arrow = (arrows or {}).get(item.id)
            if arrow is None:
                return item
            (sx, sy), (tx, ty) = arrow
            return replace(item, arrow_start=(sx + dx, sy + dy), arrow_tip=(tx + dx, ty + dy))
        r = item.rect
        moved = replace(item, rect=Rect(r.x + dx, r.y + dy, r.w, r.h))
        if item.custom_arrow:   # la flecha puesta a mano viaja con el marcador
            moved = replace(
                moved,
                arrow_start=(item.arrow_start[0] + dx, item.arrow_start[1] + dy),
                arrow_tip=(item.arrow_tip[0] + dx, item.arrow_tip[1] + dy),
            )
        return moved
    if isinstance(item, (Redaction, Highlight, Spotlight, ImageOverlay)):
        r = item.rect
        return replace(item, rect=Rect(r.x + dx, r.y + dy, r.w, r.h))
    if isinstance(item, Stroke):
        return replace(item, points=tuple((x + dx, y + dy) for x, y in item.points))
    if isinstance(item, (Arrow, Bracket)):
        return replace(
            item,
            start=(item.start[0] + dx, item.start[1] + dy),
            end=(item.end[0] + dx, item.end[1] + dy),
        )
    if isinstance(item, (StepBadge, Icon, Emoji)):
        return replace(item, center=(item.center[0] + dx, item.center[1] + dy))
    if isinstance(item, TextLabel):
        return replace(item, pos=(item.pos[0] + dx, item.pos[1] + dy))
    return item


def _drag_route_handle(a: Arrow, p: Point) -> Arrow:
    """El asa del medio de una flecha: en la Z mueve el tramo del medio (`elbow_split`); en la curva doblan el arco (`curve_bend`).
    Sin asa del medio (recta o L) no cambia nada."""
    if z_middle_handle(a) is not None:
        (x1, y1), (x2, y2) = a.start, a.end
        split = (p[1] - y1) / (y2 - y1) if a.elbow_vertical_first else (p[0] - x1) / (x2 - x1)
        # fuera de 0..1 el tramo del medio pasa de largo el inicio/final y el escalon de la Z invierte su direccion
        split = min(style.MAX_ELBOW_SPLIT, max(style.MIN_ELBOW_SPLIT, split))
        return replace(a, elbow_split=0.5 if abs(split - 0.5) < MID_SNAP else split)
    if curve_middle_handle(a) is not None:
        # el punto arrastrado es la mitad del arco: su desvio perpendicular es la mitad del de la curva
        (x1, y1), (x2, y2) = a.start, a.end
        dx, dy = x2 - x1, y2 - y1
        along = (p[0] - (x1 + x2) / 2) * -dy + (p[1] - (y1 + y2) / 2) * dx
        bend = 2 * along / (dx * dx + dy * dy)
        bend = max(-style.MAX_CURVE_BEND, min(style.MAX_CURVE_BEND, bend))
        return replace(a, curve_bend=0.0 if abs(bend) < style.CURVE_SNAP else bend)
    return a


def resize_item(
    item: Annotation, handle: Handle, p: Point, min_size: float = 4.0, arrows: Arrows | None = None, free: bool = False
) -> Annotation:
    """Mueve el asa al punto. Los rectangulos nunca bajan de min_size; si se
    arrastra el asa mas alla del lado opuesto, se queda en min_size. En un marcador, START y
    END mueven la cola o la punta de su flecha (la otra punta se queda donde estaba)."""
    if isinstance(item, Stroke):
        return _resize_stroke(item, handle, p, min_size)
    if isinstance(item, Marker) and handle in (Handle.START, Handle.END):
        arrow = (arrows or {}).get(item.id)
        if arrow is None:
            return item
        start, tip = arrow
        if handle is Handle.START:
            start = p
        else:
            tip = p
        return replace(item, arrow_start=start, arrow_tip=tip)
    if isinstance(item, Marker) and handle is Handle.ROTATE:
        return _rotate_marker(item, p)
    if isinstance(item, Marker) and handle in _RING and marker_angle(item):
        return _resize_rotated(item, handle, p, min_size)
    if isinstance(item, Marker) and handle is Handle.MID:
        arrow = (arrows or {}).get(item.id)
        if arrow is None:
            return item
        dragged = _drag_route_handle(marker_route_arrow(item, *arrow), p)
        # arrastrar el asa fija la flecha donde esta (como arrastrar una de sus puntas) y cambia su trazado
        return replace(item, arrow_start=arrow[0], arrow_tip=arrow[1], arrow_elbow_split=dragged.elbow_split,
                       arrow_curve_bend=dragged.curve_bend)
    if isinstance(item, Bracket):
        if handle is Handle.START:
            return replace(item, start=p)
        if handle is Handle.END:
            return replace(item, end=p)
        if handle is Handle.MID and bracket_geometry.tip_point(item) is not None:
            # el pico sigue al mouse: su distancia al tramo (en la normal) es la profundidad y su signo, el lado
            _u, n, length = bracket_geometry.span(item)
            mid = ((item.start[0] + item.end[0]) / 2, (item.start[1] + item.end[1]) / 2)
            along = (p[0] - mid[0]) * n[0] + (p[1] - mid[1]) * n[1]
            depth = min(style.MAX_BRACKET_DEPTH, max(style.MIN_BRACKET_DEPTH, abs(along)))
            return replace(item, depth=depth, flip=along < 0)
        return item
    if isinstance(item, Arrow):
        if handle is Handle.START:
            return replace(item, start=p)
        if handle is Handle.END:
            return replace(item, end=p)
        if handle is Handle.MID:
            return _drag_route_handle(item, p)
        return item
    if isinstance(item, Emoji):
        if handle is Handle.FLIP:   # cruzar el asa al otro lado del centro lo invierte en espejo
            return replace(item, flip=p[0] > item.center[0])
        return item
    if isinstance(item, Magnifier):
        return _resize_lens(item, handle, p, min_size)
    if isinstance(item, ImageOverlay):
        return _resize_overlay(item, handle, p, max(min_size, style.MIN_OVERLAY_SIZE), free)
    if not isinstance(item, (Marker, Redaction, Highlight, Spotlight)):
        return item
    return replace(item, rect=resize_rect(item.rect, handle, p, min_size))


def _rotate_marker(m: Marker, p: Point) -> Marker:
    """Gira el ovalo para que su asa apunte hacia `p` (grados enteros, con iman en los multiplos de 45)."""
    cx, cy = m.rect.center
    if p == (cx, cy):
        return m
    angle = round(math.degrees(math.atan2(p[1] - cy, p[0] - cx)) + 90.0) % 360
    nearest = round(angle / ROTATE_SNAP_STEP) * ROTATE_SNAP_STEP
    if abs(angle - nearest) <= ROTATE_SNAP:
        angle = nearest
    return replace(m, angle=float(angle % 360))


def _resize_rotated(m: Marker, handle: Handle, p: Point, min_size: float) -> Marker:
    """Redimensiona en el marco sin girar y recoloca el centro para que el lado opuesto no se mueva en pantalla."""
    old = m.rect.center
    angle = marker_angle(m)
    new = resize_rect(m.rect, handle, rotate_point(p, old, -angle), min_size)
    cx, cy = rotate_point(new.center, old, angle)
    return replace(m, rect=Rect(cx - new.w / 2, cy - new.h / 2, new.w, new.h))


def _resize_overlay(item: ImageOverlay, handle: Handle, p: Point, min_size: float, free: bool) -> ImageOverlay:
    """Una imagen pegada conserva la PROPORCION de su original (que no se deforme); con `free` (Mayus mientras se arrastra)
    se estira como cualquier rectangulo. Una esquina deja fija la opuesta; un lado, el lado contrario, y la otra medida
    sigue la proporcion alrededor de su centro."""
    if free or item.size[0] <= 0 or item.size[1] <= 0:
        return replace(item, rect=resize_rect(item.rect, handle, p, min_size))
    ratio = item.size[0] / item.size[1]
    r = item.rect
    min_w = max(min_size, min_size * ratio)
    min_h = max(min_size, min_size / ratio)
    if handle in (Handle.NW, Handle.NE, Handle.SE, Handle.SW):
        ax = r.right if handle in _WEST else r.x
        ay = r.bottom if handle in _NORTH else r.y
        w = (ax - p[0]) if handle in _WEST else (p[0] - ax)
        h = (ay - p[1]) if handle in _NORTH else (p[1] - ay)
        w = max(w, h * ratio, min_w)
        h = w / ratio
        x = ax - w if handle in _WEST else ax
        y = ay - h if handle in _NORTH else ay
    elif handle in (Handle.E, Handle.W):
        ax = r.right if handle is Handle.W else r.x
        w = max(min_w, (ax - p[0]) if handle is Handle.W else (p[0] - ax))
        h = w / ratio
        x = ax - w if handle is Handle.W else ax
        y = r.center[1] - h / 2
    elif handle in (Handle.N, Handle.S):
        ay = r.bottom if handle is Handle.N else r.y
        h = max(min_h, (ay - p[1]) if handle is Handle.N else (p[1] - ay))
        w = h * ratio
        x = r.center[0] - w / 2
        y = ay - h if handle is Handle.N else ay
    else:
        return item
    return replace(item, rect=Rect(x, y, w, h))


def _resize_stroke(s: Stroke, handle: Handle, p: Point, min_size: float) -> Stroke:
    """Escala los puntos del trazo: su caja pasa de la actual a la que da mover el asa (el grosor no cambia)."""
    if not s.points:
        return s
    old = _stroke_box(s)
    new = resize_rect(old, handle, p, min_size)
    sx = new.w / old.w if old.w > 1e-9 else 1.0
    sy = new.h / old.h if old.h > 1e-9 else 1.0
    return replace(s, points=tuple(((x - old.x) * sx + new.x, (y - old.y) * sy + new.y) for x, y in s.points))


def _resize_lens(m: Magnifier, handle: Handle, p: Point, min_size: float) -> Magnifier:
    """El asa LENS cambia el zoom anclando la esquina superior izquierda del lente;
    las demas redimensionan la zona de origen."""
    if handle is Handle.CONN_START:
        return replace(m, connector_start=lens.border_fraction(lens.effective_source(m), lens.is_round(m), p))
    if handle is Handle.CONN_END:
        return replace(m, connector_end=lens.border_fraction(lens.lens_rect(m), lens.is_round(m), p))
    if handle is not Handle.LENS:
        return replace(m, source=resize_rect(lens.effective_source(m), handle, p, min_size))
    box, src = lens.lens_rect(m), lens.effective_source(m)
    zoom = max((p[0] - box.x) / src.w, (p[1] - box.y) / src.h)
    zoom = min(max(zoom, lens.MIN_ZOOM), lens.MAX_ZOOM)
    return replace(m, zoom=zoom, lens_center=(box.x + src.w * zoom / 2, box.y + src.h * zoom / 2))


def resize_rect(r: Rect, handle: Handle, p: Point, min_size: float) -> Rect:
    left, top, right, bottom = r.x, r.y, r.right, r.bottom
    if handle in _WEST:
        left = p[0]
    if handle in _EAST:
        right = p[0]
    if handle in _NORTH:
        top = p[1]
    if handle in _SOUTH:
        bottom = p[1]
    if right - left < min_size:
        if handle in _WEST:
            left = right - min_size
        else:
            right = left + min_size
    if bottom - top < min_size:
        if handle in _NORTH:
            top = bottom - min_size
        else:
            bottom = top + min_size
    return Rect(left, top, right - left, bottom - top)


def rect_from_points(a: Point, b: Point) -> Rect:
    """Rectangulo normalizado entre dos esquinas cualesquiera."""
    x0, x1 = sorted((a[0], b[0]))
    y0, y1 = sorted((a[1], b[1]))
    return Rect(x0, y0, x1 - x0, y1 - y0)
