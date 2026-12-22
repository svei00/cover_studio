"""Constantes de identidad visual para las anotaciones. Los valores vienen de
Doc.marker() y Doc.step() en infographic_builder.py (skill excel-solutions-social);
se copian aqui porque el builder vive fuera del repo."""

from __future__ import annotations

GLOW_GOLD = "#E8B95C"
RED = "#621132"
CREAM = "#F1EBDF"
GOLD = "#B38E5D"
TAN = "#D4C19C"
CARD_FILL = "#1B3350"
PAGE_BG = "#14263A"
SUCCESS_FILL = "#123322"
SUCCESS_GREEN = "#21B868"

FONT = "Liberation Sans, Arial, Helvetica, sans-serif"

# El builder dibuja sobre un lienzo de ~1600 px; todo se escala contra ese ancho.
REFERENCE_WIDTH = 1600
MIN_SCALE = 0.5
MAX_SCALE = 4.0

# Anillos del resplandor: (separacion, opacidad), calibrados el 2026-09-02.
GLOW_RINGS: tuple[tuple[float, float], ...] = tuple(
    (i * 2.2, round(0.55 * (1 - i / 10.0) ** 1.6, 4)) for i in range(1, 10)
)
GLOW_RING_WIDTH = 4.5
CONNECTOR_GLOW_STRENGTH = 0.45   # el halo del conector apila 9 lineas llenas: cada una va a esta fraccion de la opacidad del anillo
# Ajuste del resplandor por anotacion: intensidad (multiplica la opacidad) y grosor (multiplica el alcance). 1.0 = el de siempre.
DEFAULT_GLOW_STRENGTH = 1.0
MIN_GLOW_STRENGTH = 0.1
MAX_GLOW_STRENGTH = 2.0
DEFAULT_GLOW_SIZE = 1.0
MIN_GLOW_SIZE = 0.3
MAX_GLOW_SIZE = 3.0


def glow_rings(strength: float = DEFAULT_GLOW_STRENGTH, size: float = DEFAULT_GLOW_SIZE) -> tuple[tuple[float, float], ...]:
    """Los anillos del resplandor con la intensidad y el grosor de la anotacion. UNA sola fuente de verdad: lo que se
    dibuja y lo que se calcula (cotas, margen) salen de aqui. Con los valores por defecto devuelve GLOW_RINGS tal cual."""
    return tuple((off * size, min(1.0, op * strength)) for off, op in GLOW_RINGS)


def glow_ring_width(size: float = DEFAULT_GLOW_SIZE) -> float:
    """Ancho de cada anillo. Crece con el grosor del halo para que los anillos sigan pegados (si no, con un halo
    ancho se ven nueve lineas sueltas); con un halo mas chico se queda como siempre."""
    return GLOW_RING_WIDTH * max(1.0, size)


# Resaltador: colores estandar de papeleria (medidos sobre fondo claro con Marcador y sobre
# fondo oscuro con Translucido, 2026-10).
HIGHLIGHT_YELLOW = "#FFF200"
HIGHLIGHT_SWATCHES: tuple[tuple[str, str], ...] = (
    ("Amarillo", HIGHLIGHT_YELLOW),
    ("Verde", "#7CFC00"),
    ("Rosa", "#FF69B4"),
    ("Naranja", "#FFA500"),
    ("Azul claro", "#00BFFF"),
)
HIGHLIGHT_RADIUS = 3.0          # esquinas del resaltador a escala 1
MAX_HIGHLIGHT_RADIUS = 30.0
HIGHLIGHT_MARKER_OPACITY = 1.0   # modo Marcador (multiplicar): el color puro, el texto sigue negro
HIGHLIGHT_OVERLAY_OPACITY = 0.5  # modo Translucido: se ve sobre fondos oscuros, el texto pierde algo de contraste

MARKER_STROKE = 5.0
MIN_LINE_WIDTH = 1.0
MAX_LINE_WIDTH = 24.0
DEFAULT_LENS_CORNER = 0.12   # esquinas del lente rectangular, como fraccion del lado menor
DEFAULT_LENS_FRAME_WIDTH = 4.0   # grosor del marco del lente (a escala 1); el origen y el conector llevan la mitad
MIN_LENS_FRAME_WIDTH = 1.0
MAX_LENS_FRAME_WIDTH = 20.0
MIN_LENS_PART_WIDTH = 0.5    # grosor propio del origen o del conector
MAX_LENS_PART_WIDTH = 20.0
MARKER_RX = 6.0
# Ovalo de pincel (core/annotate/brush_oval.py): una brochada de vuelta y media. Empieza arriba a la izquierda con la punta roma,
# rodea, vuelve por dentro sobre el inicio y sale en un rabito fino hacia afuera por la derecha. Un temblor suave del radio,
# fijo por marcador (depende de su id), evita que baile entre repintados.
SKETCH_OVAL_POINTS = 120
SKETCH_OVAL_SWEEP = 9.0        # radianes recorridos: 2*pi (6.28) mas ~160 grados de la segunda pasada
SKETCH_OVAL_START = -2.6       # angulo del inicio (arriba a la izquierda; y crece hacia abajo)
SKETCH_OVAL_WOBBLE = 0.034     # amplitud del temblor de 2 ondas (fraccion del radio)
SKETCH_OVAL_WOBBLE_3 = 0.020
SKETCH_OVAL_WOBBLE_5 = 0.012
SKETCH_OVAL_CORE = 0.90        # radio base de la pasada (deja sitio al grosor y al rabito que sale hacia afuera)
# radio relativo segun el avance (0 a 1): vuelta de fuera, tramo de dentro sobre el inicio y rabito que sale hacia afuera
SKETCH_OVAL_RADIUS = ((0.0, 1.0), (0.50, 1.0), (0.70, 0.93), (0.86, 0.94), (1.0, 1.10))
SKETCH_OVAL_WIDTH = 3.0        # grosor maximo, en multiplos del trazo del marco
SKETCH_OVAL_WIDTH_CAP = 0.30   # y nunca mas de esta fraccion del lado menor del ovalo
SKETCH_OVAL_START_WIDTH = 0.22  # grosor de la punta del inicio (fraccion del maximo)
SKETCH_OVAL_RAMP = 0.12        # en que parte del recorrido alcanza el grosor maximo
SKETCH_OVAL_TAIL_AT = 0.80     # desde donde se afila el rabito final
ARROW_LENGTH = 72.0
ARROW_GAP = 6.0
ARROW_HEAD = 13.0
ARROW_SHAFT_INSET = 1.0     # cuanto entra el palo en el triangulo de la punta (en largos de punta; el triangulo mide 1.3)
ARROW_GLOW_OPACITY = 0.30
ARROW_GLOW_EXTRA = 8.0

# Lapiz y resaltador a mano alzada
PEN_WIDTH = 4.0
PEN_MARKER_WIDTH = 22.0
MIN_PEN_WIDTH = 1.0
MAX_PEN_WIDTH = 80.0

# Foco: lo de FUERA de la zona se oscurece y/o se desenfoca (se aplica al bitmap, no es una primitiva)
FOCUS_DIM = 0.55          # opacidad del oscurecido por defecto
MAX_FOCUS_DIM = 0.95
MAX_FOCUS_BLUR = 60.0     # radio maximo del desenfoque, en px de la captura
MAX_FOCUS_CORNER = 200.0

# Flecha dinamica (estilo ShareX): cuerpo conico, punta grande y solida, curva y sombra suave. Todo es opcional: con los valores por
# defecto de la anotacion la flecha es la de siempre.
ARROW_TAIL_RATIO = 0.18         # grosor de la cola de un cuerpo conico respecto al de la punta (1.0 = parejo)
MIN_HEAD_SIZE = 0.5
MAX_HEAD_SIZE = 3.0
DYNAMIC_ARROW_WIDTH = 7.0       # la herramienta Flecha crea la dinamica: mas gruesa que la de siempre (5)...
DYNAMIC_HEAD_SIZE = 1.5         # ...y con la punta mas grande
DEFAULT_CURVE_BEND = 0.25       # curvatura al pasar a "Curvo": desvio del arco, como fraccion del largo de la flecha
MAX_CURVE_BEND = 1.0
CURVE_SNAP = 0.03               # al soltar el asa de la curva a menos de esto de 0, queda recta
ARROW_SHADOW_DY = 4.0           # cuanto cae la sombra hacia abajo (a escala 1)
ARROW_SHADOW_CORE = 0.30        # opacidad del nucleo de la sombra con intensidad 1
MIN_ARROW_SHADOW = 0.1
MAX_ARROW_SHADOW = 2.0
ARROW_SHADOW_RINGS: tuple[tuple[float, float], ...] = tuple(
    (i * 1.0, round(0.10 * (1 - i / 7.0) ** 1.5, 4)) for i in range(1, 7)
)


# Llave, corchete, parentesis y cota (`Bracket`)
BRACKET_WIDTH = 4.0
MIN_BRACKET_DEPTH = 4.0                # alto del pico respecto al tramo (px de la captura)
MAX_BRACKET_DEPTH = 400.0
MIN_DEFAULT_BRACKET_DEPTH = 14.0       # al dibujarla: proporcional al largo, entre estos dos
MAX_DEFAULT_BRACKET_DEPTH = 60.0
DEFAULT_BRACKET_DEPTH_RATIO = 0.12
BRACKET_SQUARE_CORNER = 8.0            # esquinas del corchete
BRACKET_DIM_OVERSHOOT = 5.0            # cuanto pasan de la linea las lineas de extension de la cota
BRACKET_TIP_GAP = 6.0                  # separacion entre el pico y su texto o icono (a escala 1)
BRACKET_LABEL_SIZE = 22.0
MIN_LABEL_SIZE = 8.0
MAX_LABEL_SIZE = 120.0
DEFAULT_TIP_ICON_SIZE = 14.0           # radio del icono del pico (a escala 1)
MIN_TIP_ICON_SIZE = 4.0
MAX_TIP_ICON_SIZE = 100.0
MAX_LABEL_LENGTH = 200
BRACKET_QUICK_TEXTS = ("Total", "Error", "Paso 1", "Paso 2", "Ojo", "Importante", "Nota")


def arrow_shadow_rings(strength: float = 1.0) -> tuple[tuple[float, float], ...]:
    """Capas del desenfoque de la sombra de una flecha: (separacion, opacidad), con la intensidad aplicada."""
    return tuple((off, min(1.0, op * strength)) for off, op in ARROW_SHADOW_RINGS)


def arrow_shadow_core(strength: float = 1.0) -> float:
    return min(1.0, ARROW_SHADOW_CORE * strength)

# Imagen pegada encima (Ctrl+Shift+V): se compone en el bitmap. La sombra "flotante" imita la de los menus de Windows 11:
# suave, un poco hacia abajo y tenue. Las medidas son para escala 1 y se multiplican por la escala del documento.
MIN_OVERLAY_SIZE = 12.0         # lado minimo al redimensionar (px de la captura)
MAX_OVERLAY_CORNER = 80.0
OVERLAY_SHADOW_BLUR = 10.0      # desviacion del desenfoque de la sombra
OVERLAY_SHADOW_DY = 6.0         # cuanto cae hacia abajo
OVERLAY_SHADOW_ALPHA = 0.34     # opacidad del negro de la sombra con intensidad 1
MIN_SHADOW_STRENGTH = 0.1
MAX_SHADOW_STRENGTH = 2.0
OVERLAY_BORDER_ALPHA = 80       # 0-255: borde fino gris que separa la imagen del fondo

STEP_RADIUS = 20.0
STEP_STROKE = 2.5
STEP_FONT_SIZE = 17.0
STEP_NUMBER_RATIO = STEP_FONT_SIZE / STEP_RADIUS   # tamano automatico del numero respecto al paso
STEP_LABEL_MAX_WIDTH = 1.5      # ancho maximo de las letras o romanos, como fraccion del radio
STEP_DIAMOND_FACTOR = 1.25      # semidiagonal del rombo / radio: misma area que el circulo
STEP_ROUNDED_CORNER = 0.4       # esquinas del cuadrado redondeado, como fraccion del radio
MIN_STEP_SIZE = 8.0
MAX_STEP_SIZE = 80.0
MIN_STEP_STROKE = 0.5
MAX_STEP_STROKE = 12.0
MIN_NUMBER_SIZE = 6.0
MAX_NUMBER_SIZE = 120.0

# Iconos (check, cruz, alerta...): vectoriales propios, se dibujan igual en pantalla y en el PNG/SVG
EMOJI_SIZE = 24.0           # radio de un emoji sello a escala 1 (48 px de lado)
MIN_EMOJI_SIZE = 8.0
MAX_EMOJI_SIZE = 160.0
EMOJI_RENDER_PX = 320       # lado con el que se rasteriza un emoji (se reduce al dibujarlo: nitido hasta tamanos grandes)
EMOJI_FILL = 0.94           # cuanto del cuadrado llena el glifo ya recortado (el resto es margen)
EMOJI_SHADOW_DY = 0.14      # cuanto cae la sombra, como fraccion del radio
EMOJI_SHADOW_BLUR = 0.035   # desenfoque de la sombra, como fraccion del lado del emoji
EMOJI_SHADOW_OPACITY = 0.45 # opacidad maxima de la sombra con intensidad 1
EMOJI_SHADOW_PAD = 0.25     # holgura (fraccion del lado, por cada lado) de la imagen de la sombra: el desenfoque se sale del glifo
ICON_RADIUS = 20.0          # radio a escala 1
MIN_ICON_SIZE = 8.0
MAX_ICON_SIZE = 120.0
ICON_RING = 0.12            # borde blanco que los separa de la captura, como fraccion del radio
ICON_STROKE = 0.17          # grosor del simbolo (fraccion del radio)
ICON_OUTLINE = 0.11         # grosor del contorno en el estilo Contorno
ICON_SYMBOL_BOOST = 1.4     # sin contenedor el simbolo se agranda (si no, se ve diminuto)
ICON_LIGHT = "#FFFFFF"
ICON_COLORS: dict[str, str] = {   # color de fabrica de cada icono (clave = IconKind.value)
    "check": "#21B868", "cross": "#D32F2F", "warning": "#F2A900", "info": "#2F80D6",
    "question": "#7B61C9", "star": "#E8B95C", "plus": "#21B868", "minus": "#D32F2F",
}

TEXT_LINE_HEIGHT = 1.25
TEXT_DEFAULT_OPACITY = 0.8      # opacidad de las etiquetas nuevas (y del texto del pico de una llave nueva)
MIN_ELBOW_SPLIT = -1.0          # la Z puede pasar del inicio/final: asi el asa del medio cambia la direccion del escalon
MAX_ELBOW_SPLIT = 2.0

# Presets de etiqueta de texto. Las claves son campos de TextLabel.
TEXT_PRESETS: dict[str, dict] = {
    "nota": {
        "color": CREAM, "bg": CARD_FILL, "border": TAN, "outline": None,
    },
    "exito": {
        "color": CREAM, "bg": SUCCESS_FILL, "border": SUCCESS_GREEN, "outline": None,
    },
    "alerta": {
        "color": CREAM, "bg": CARD_FILL, "border": RED, "border_width": 3.0, "outline": None,
    },
    # Alerta 2: la misma forma que Alerta, en el rojo de siempre (fondo, borde y letra blanca)
    "alerta2": {
        "color": "#FFFFFF", "bg": "#D32F2F", "border": "#8E1B1B", "border_width": 3.0, "outline": None,
    },
    # Nota 2: la misma forma que Nota, con el color de una nota post-it
    "nota2": {
        "color": "#333333", "bg": "#FFF3A3", "border": "#E0C84A", "outline": None,
    },
    "libre": {
        "color": CREAM, "bg": None, "border": None, "outline": PAGE_BG,
    },
}


def auto_scale(image_width: float) -> float:
    """Factor de escala de trazos segun el ancho de la imagen, acotado."""
    return min(MAX_SCALE, max(MIN_SCALE, image_width / REFERENCE_WIDTH))
