"""Ovalo "de pincel": una pasada de brocha que da una vuelta y media, como el que se dibuja a mano para encerrar algo. Empieza
con la punta roma arriba a la izquierda, engrosa, rodea el ovalo, vuelve por dentro sobre el inicio (el tramo de arriba queda
mas grueso) y sale en un rabito fino hacia afuera por la derecha. Geometria pura, sin Qt: el centro de la pasada con su
temblor, y el contorno relleno que resulta de darle a esa linea un grosor variable."""
from __future__ import annotations

import math

from core.annotate import style

Point = tuple[float, float]
Phases = tuple[float, float, float, float]


def _smooth(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3.0 - 2.0 * x)


def _radius_scale(t: float) -> float:
    """Cuanto del radio ocupa la pasada en `t` (0 a 1 del recorrido): la vuelta de fuera, la de dentro y el rabito."""
    points = style.SKETCH_OVAL_RADIUS
    if t <= points[0][0]:
        return points[0][1]
    for (t0, r0), (t1, r1) in zip(points, points[1:]):
        if t <= t1:
            return r0 + (r1 - r0) * _smooth((t - t0) / (t1 - t0))
    return points[-1][1]


def centerline(center: Point, rx: float, ry: float, phases: Phases) -> tuple[Point, ...]:
    """Puntos del centro de la pasada. `phases` (del id del marco) fija el temblor y desplaza un poco donde empieza."""
    if rx <= 0 or ry <= 0:
        return ()
    cx, cy = center
    p1, p2, p3, p4 = phases
    a0 = style.SKETCH_OVAL_START + 0.25 * math.sin(p4)
    out: list[Point] = []
    for i in range(style.SKETCH_OVAL_POINTS + 1):
        t = i / style.SKETCH_OVAL_POINTS
        a = a0 + t * style.SKETCH_OVAL_SWEEP
        wobble = (
            style.SKETCH_OVAL_WOBBLE * math.sin(2 * a + p1)
            + style.SKETCH_OVAL_WOBBLE_3 * math.sin(3 * a + p2)
            + style.SKETCH_OVAL_WOBBLE_5 * math.sin(5 * a + p3)
        )
        r = style.SKETCH_OVAL_CORE * _radius_scale(t) * (1.0 + wobble)
        out.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
    return tuple(out)


def _widths(line: tuple[Point, ...], center: Point, peak: float) -> list[float]:
    """Grosor en cada punto: punta roma que engrosa, mas grueso arriba y a la izquierda que abajo y a la derecha, y el rabito
    final que se afila hasta casi cero."""
    n = len(line) - 1
    widths: list[float] = []
    for i, (x, y) in enumerate(line):
        t = i / n
        start = style.SKETCH_OVAL_START_WIDTH + (1.0 - style.SKETCH_OVAL_START_WIDTH) * _smooth(t / style.SKETCH_OVAL_RAMP)
        tail = (1.0 - _smooth((t - style.SKETCH_OVAL_TAIL_AT) / (1.0 - style.SKETCH_OVAL_TAIL_AT))) ** 0.9
        a = math.atan2(y - center[1], x - center[0])
        shade = max(0.6, 1.0 - 0.22 * math.sin(a) - 0.10 * math.cos(a))
        widths.append(peak * start * max(0.03, tail) * shade)
    return widths


def peak_width(base: float, rx: float, ry: float) -> float:
    """Grosor maximo de la brocha: unas veces el trazo de siempre, sin pasar de una fraccion del lado menor del ovalo ni de lo que
    permite su curvatura (si no, el contorno se dobla sobre si mismo en las puntas de un ovalo muy aplastado)."""
    wanted = base * style.SKETCH_OVAL_WIDTH
    smallest = min(rx, ry)
    curvature = smallest * smallest / max(rx, ry)
    return max(0.5 * base, min(wanted, style.SKETCH_OVAL_WIDTH_CAP * 2 * smallest, 1.5 * curvature))


def outline(center: Point, rx: float, ry: float, phases: Phases, base: float) -> tuple[Point, ...]:
    """Poligono relleno de la pasada: el borde izquierdo de ida, el derecho de vuelta y la punta redonda del inicio. Se pinta
    con relleno de regla "no cero" (la pasada se solapa consigo misma y las dos vueltas deben sumarse, no anularse)."""
    line = centerline(center, rx, ry, phases)
    if len(line) < 3:
        return ()
    widths = _widths(line, center, peak_width(base, rx, ry))
    left: list[Point] = []
    right: list[Point] = []
    normals: list[Point] = []
    tangents: list[Point] = []
    for i, (x, y) in enumerate(line):
        ax, ay = line[max(0, i - 1)]
        bx, by = line[min(len(line) - 1, i + 1)]
        length = math.hypot(bx - ax, by - ay) or 1.0
        tx, ty = (bx - ax) / length, (by - ay) / length
        nx, ny = -ty, tx
        half = widths[i] / 2
        left.append((x + nx * half, y + ny * half))
        right.append((x - nx * half, y - ny * half))
        normals.append((nx, ny))
        tangents.append((tx, ty))
    cap: list[Point] = []
    half0 = widths[0] / 2
    (x0, y0), (nx, ny), (tx, ty) = line[0], normals[0], tangents[0]
    for k in range(1, 6):
        phi = math.pi * k / 6
        cap.append((x0 + half0 * (-nx * math.cos(phi) - tx * math.sin(phi)),
                    y0 + half0 * (-ny * math.cos(phi) - ty * math.sin(phi))))
    return tuple(left + right[::-1] + cap)
