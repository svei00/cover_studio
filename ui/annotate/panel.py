"""Panel de propiedades de la anotacion seleccionada. Cada control empuja un
cambio al EditController (que lo fusiona en un solo paso de deshacer)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)

from core.annotate.bounds import items_outside_view, required_padding
from core.annotate.lens import MAX_ZOOM, MIN_ZOOM, RECOMMENDED_MAX_ZOOM
from core.annotate.model import (
    Arrow,
    ArrowBody,
    Bracket,
    BracketKind,
    ArrowSide,
    ConnectorRoute,
    HeadStyle,
    Highlight,
    HighlightMode,
    Emoji,
    Icon,
    IconKind,
    IconStyle,
    ImageOverlay,
    LensShape,
    LineStyle,
    Magnifier,
    Marker,
    MarkerShape,
    PenMode,
    Redaction,
    Spotlight,
    StepBadge,
    StepNumbering,
    StepShape,
    Stroke,
    TextAlign,
    TextLabel,
    TipContent,
)
from core.annotate import overlay as overlay_geometry
from core.annotate.layers import Order
from core.annotate.palette import PALETTE_LABELS
from core.brand import brand_palette
from core.annotate.primitives import doc_scale
from core.annotate.style import (
    ICON_COLORS,
    ICON_LIGHT,
    ICON_RADIUS,
    MAX_ICON_SIZE,
    MIN_ICON_SIZE,
    DEFAULT_GLOW_SIZE,
    DEFAULT_GLOW_STRENGTH,
    MAX_GLOW_SIZE,
    MAX_GLOW_STRENGTH,
    MIN_GLOW_SIZE,
    MIN_GLOW_STRENGTH,
)
from core.annotate.style import (
    CARD_FILL,
    FOCUS_DIM,
    BRACKET_LABEL_SIZE,
    BRACKET_QUICK_TEXTS,
    BRACKET_WIDTH,
    DEFAULT_CURVE_BEND,
    DEFAULT_TIP_ICON_SIZE,
    DYNAMIC_ARROW_WIDTH,
    DYNAMIC_HEAD_SIZE,
    EMOJI_SIZE,
    MAX_ARROW_SHADOW,
    MAX_EMOJI_SIZE,
    MIN_EMOJI_SIZE,
    MAX_BRACKET_DEPTH,
    MAX_LABEL_SIZE,
    MAX_TIP_ICON_SIZE,
    MIN_BRACKET_DEPTH,
    MIN_LABEL_SIZE,
    MIN_TIP_ICON_SIZE,
    MAX_CURVE_BEND,
    MAX_FOCUS_BLUR,
    MAX_HEAD_SIZE,
    MIN_ARROW_SHADOW,
    MIN_HEAD_SIZE,
    MAX_OVERLAY_CORNER,
    MAX_SHADOW_STRENGTH,
    MIN_SHADOW_STRENGTH,
    MAX_FOCUS_CORNER,
    MAX_FOCUS_DIM,
    CREAM,
    DEFAULT_LENS_CORNER,
    DEFAULT_LENS_FRAME_WIDTH,
    HIGHLIGHT_MARKER_OPACITY,
    HIGHLIGHT_OVERLAY_OPACITY,
    RED,
    TEXT_DEFAULT_OPACITY,
    MIN_ELBOW_SPLIT,
    MAX_ELBOW_SPLIT,
    HIGHLIGHT_RADIUS,
    HIGHLIGHT_SWATCHES,
    PEN_MARKER_WIDTH,
    PEN_WIDTH,
    MARKER_STROKE,
    MAX_HIGHLIGHT_RADIUS,
    MAX_PEN_WIDTH,
    MAX_LENS_FRAME_WIDTH,
    MAX_LENS_PART_WIDTH,
    MAX_LINE_WIDTH,
    MAX_NUMBER_SIZE,
    MAX_SCALE,
    MAX_STEP_SIZE,
    MAX_STEP_STROKE,
    MIN_LENS_FRAME_WIDTH,
    MIN_LENS_PART_WIDTH,
    MIN_LINE_WIDTH,
    MIN_NUMBER_SIZE,
    MIN_PEN_WIDTH,
    MIN_SCALE,
    MIN_STEP_SIZE,
    MIN_STEP_STROKE,
    STEP_RADIUS,
    STEP_STROKE,
    TEXT_PRESETS,
)
from core.annotate import bracket as bracket_geometry
from ui.annotate.controller import DEFAULT_REDACTION_BLOCK, EditController, Tool
from ui.annotate.emoji_picker import EmojiPickerDialog, emoji_font
from core.annotate.align import Align, Distribute
from ui.annotate.align_icons import align_icon, distribute_icon
from ui.annotate.icon_pixmap import ICON_LABELS, icon_for
from ui.widgets import ColorPickerButton, ColorSwatchRow

ARROW_LABELS = {
    ArrowSide.AUTO: "Automatica",
    ArrowSide.LEFT: "Izquierda",
    ArrowSide.RIGHT: "Derecha",
    ArrowSide.TOP: "Arriba",
    ArrowSide.BOTTOM: "Abajo",
    ArrowSide.NONE: "Sin flecha",
}
ALIGN_LABELS = {TextAlign.LEFT: "Izquierda", TextAlign.CENTER: "Centrada"}
LINE_STYLE_LABELS = {
    LineStyle.SOLID: "Continua",
    LineStyle.DASHED: "De rayas",
    LineStyle.DOTTED: "De puntos",
    LineStyle.DASH_DOT: "Raya y punto",
}
CONNECTOR_ROUTE_LABELS = {ConnectorRoute.STRAIGHT: "Recto", ConnectorRoute.ELBOW: "Con codo"}
ARROW_ROUTE_LABELS = {**CONNECTOR_ROUTE_LABELS, ConnectorRoute.CURVE: "Curvo"}   # la lupa no tiene curva
BODY_LABELS = {ArrowBody.UNIFORM: "Parejo", ArrowBody.TAPERED: "Conico"}
MARKER_SHAPE_LABELS = {
    MarkerShape.RECT: "Rectangulo",
    MarkerShape.CIRCLE: "Circulo",
    MarkerShape.OVAL: "Ovalo",
    MarkerShape.SKETCH_OVAL: "Ovalo a mano",
}
BRACKET_KIND_LABELS = {
    BracketKind.BRACE: "Llave { }", BracketKind.SQUARE: "Corchete [ ]", BracketKind.PAREN: "Parentesis ( )",
    BracketKind.DIMENSION: "Cota |<->|",
}
BRACKET_TITLES = {
    BracketKind.BRACE: "Llave", BracketKind.SQUARE: "Corchete", BracketKind.PAREN: "Parentesis", BracketKind.DIMENSION: "Cota",
}
TIP_LABELS = {TipContent.NONE: "Nada", TipContent.TEXT: "Texto", TipContent.ICON: "Icono"}
ALIGN_TIPS = {
    Align.LEFT: "Alinear a la izquierda",
    Align.CENTER_H: "Centrar horizontalmente (centros en una misma vertical)",
    Align.RIGHT: "Alinear a la derecha",
    Align.TOP: "Alinear arriba",
    Align.MIDDLE_V: "Centrar verticalmente (centros en una misma horizontal)",
    Align.BOTTOM: "Alinear abajo",
}
DISTRIBUTE_TIPS = {
    Distribute.HORIZONTAL: "Distribuir horizontalmente: el mismo hueco entre columnas",
    Distribute.VERTICAL: "Distribuir verticalmente: el mismo hueco entre filas",
}
ICON_STYLE_LABELS = {IconStyle.SEAL: "Sello", IconStyle.OUTLINE: "Contorno", IconStyle.SYMBOL: "Solo simbolo"}
HEAD_LABELS = {HeadStyle.NONE: "Sin punta", HeadStyle.ARROW: "Flecha", HeadStyle.DOT: "Punto"}
# sin scroll horizontal, el panel debe caber la pagina mas ancha (325 px en Windows) mas margenes y barra vertical;
# con 290 el borde derecho salia cortado. Se mide en la ventana real: las fuentes de las pruebas (offscreen) son otras.
PANEL_WIDTH = 370
STEP_NUMBERING_LABELS = {
    StepNumbering.NUMBER: "1, 2, 3",
    StepNumbering.ORDINAL: "1º, 2º, 3º",
    StepNumbering.UPPER: "A, B, C",
    StepNumbering.LOWER: "a, b, c",
    StepNumbering.ROMAN: "I, II, III",
    StepNumbering.ROMAN_LOWER: "i, ii, iii",
}
STEP_SHAPE_LABELS = {
    StepShape.CIRCLE: "Circulo",
    StepShape.SQUARE: "Cuadrado",
    StepShape.ROUNDED: "Cuadrado redondeado",
    StepShape.DIAMOND: "Rombo",
}
LENS_SHAPE_LABELS = {
    LensShape.CIRCLE: "Circular",
    LensShape.ELLIPSE: "Ovalada",
    LensShape.ROUNDED: "Rectangular",
}
HIGHLIGHT_MODE_LABELS = {
    HighlightMode.MARKER: "Marcador",
    HighlightMode.OVERLAY: "Translucido",
}
PEN_MODE_LABELS = {
    PenMode.PEN: "Lapiz",
    PenMode.MARKER: "Resaltador",
    PenMode.OVERLAY: "Resaltador translucido",
}
PRESET_LABELS = {
    "nota": "Nota",
    "nota2": "Nota 2",
    "exito": "Exito",
    "alerta2": "Alerta",      # es el estilo por defecto (el rojo #D32F2F)
    "alerta": "Alerta 2",     # el otro (fondo de tarjeta con borde rojo #621132)
    "libre": "Libre (con contorno)",
}

(_PAGE_EMPTY, _PAGE_MARKER, _PAGE_ARROW, _PAGE_STEP, _PAGE_TEXT, _PAGE_REDACTION, _PAGE_LENS,
 _PAGE_CROP, _PAGE_HIGHLIGHT, _PAGE_STROKE, _PAGE_FOCUS, _PAGE_ICON, _PAGE_MULTI, _PAGE_IMAGE, _PAGE_BRACKET,
 _PAGE_EMOJI) = range(16)


RESET_TIP = "Doble clic para restablecer el valor por defecto"
_TEXT_DEFAULT_SIZE = 28.0


class _ResetLabel(QLabel):
    """Etiqueta de un control: con doble clic lo devuelve a su valor por defecto (como en
    DaVinci Resolve)."""

    doubleClicked = Signal()

    def __init__(self, text: str, parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.setToolTip(RESET_TIP)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802 (Qt override)
        self.doubleClicked.emit()


class _ColorRow(QWidget):
    """Selector de color de una anotacion, con un boton para volver al color de la
    paleta del documento (cuando la anotacion tiene uno propio)."""

    changed = Signal(object)  # "#RRGGBB" o None (volver al de la paleta)

    def __init__(
        self,
        parent: QWidget | None = None,
        reset_text: str = "Paleta",
        reset_tip: str = "Volver al color de la paleta del documento",
        reset_value: str | None = None,
    ) -> None:
        super().__init__(parent)
        self._silent = False
        self._reset_value = reset_value
        self._picker = ColorPickerButton("#000000")
        self._picker.colorChanged.connect(self._on_picked)
        self._reset = QToolButton()
        self._reset.setText(reset_text)
        self._reset.setToolTip(reset_tip)
        self._reset.clicked.connect(lambda: self.changed.emit(self._reset_value))
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._picker, stretch=1)
        layout.addWidget(self._reset)

    def set_value(self, effective: str, overridden: bool) -> None:
        """Muestra el color vigente sin emitir `changed` (no es una edicion del usuario)."""
        self._silent = True
        try:
            self._picker.set_hex_color(effective)
        finally:
            self._silent = False
        self._reset.setEnabled(overridden)

    def hex_color(self) -> str:
        return self._picker.hex_color()

    def _on_picked(self, hex_color: str) -> None:
        if not self._silent:
            self.changed.emit(hex_color)


class PropertiesPanel(QWidget):
    editBrandRequested = Signal()   # el boton 'Editar colores de marca...': lo atiende la ventana principal

    def __init__(self, controller: EditController, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._c = controller
        self._syncing = False
        self._resets: list[tuple[QToolButton, Callable[[], bool]]] = []
        self.setFixedWidth(PANEL_WIDTH)

        self._title = QLabel("Propiedades")
        font = self._title.font()
        font.setBold(True)
        self._title.setFont(font)

        self._pages = QStackedWidget()
        self._pages.addWidget(self._build_document_page())
        self._pages.addWidget(self._build_marker_page())
        self._pages.addWidget(self._build_arrow_page())
        self._pages.addWidget(self._build_step_page())
        self._pages.addWidget(self._build_text_page())
        self._pages.addWidget(self._build_redaction_page())
        self._pages.addWidget(self._build_lens_page())
        self._pages.addWidget(self._build_crop_page())
        self._pages.addWidget(self._build_highlight_page())
        self._pages.addWidget(self._build_stroke_page())
        self._pages.addWidget(self._build_focus_page())
        self._pages.addWidget(self._build_icon_page())
        self._pages.addWidget(self._build_multi_page())
        self._pages.addWidget(self._build_image_page())   # el orden DEBE coincidir con los indices _PAGE_*
        self._pages.addWidget(self._build_bracket_page())
        self._pages.addWidget(self._build_emoji_page())

        # la pagina de la lupa es larga: el panel tiene scroll cuando la ventana es baja
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        # la pagina mide lo que necesita; el espacio que sobra lo absorbe un relleno (si no, el formulario
        # reparte ese espacio entre sus filas y quedan huecos enormes)
        holder = QWidget()
        holder_layout = QVBoxLayout(holder)
        holder_layout.setContentsMargins(0, 0, 0, 0)
        holder_layout.addWidget(self._pages)
        holder_layout.addStretch(1)
        self._scroll.setWidget(holder)
        self._align_strip = self._build_align_strip()
        layout = QVBoxLayout(self)
        layout.addWidget(self._title)
        layout.addWidget(self._align_strip)
        layout.addWidget(self._scroll, stretch=1)

        controller.selectionChanged.connect(self.sync)
        controller.toolChanged.connect(lambda _tool: self.sync())
        controller.cropDraftChanged.connect(self._update_crop_size)
        controller.changed.connect(self.sync)
        controller.textEditRequested.connect(self.focus_text)
        self.sync()  # estado inicial coherente: sin captura no se muestran los grupos del documento

    # ------------------------------------------------------------------
    # Paginas
    # ------------------------------------------------------------------

    def _build_document_page(self) -> QWidget:
        """Pagina sin seleccion: ayuda breve y propiedades del documento."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        hint = QLabel("Selecciona una anotacion para editarla, o elige una herramienta y dibuja sobre la captura.")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self._doc_group = QGroupBox("Documento")
        form = QFormLayout(self._doc_group)
        self._padding_spin = QSpinBox()
        self._padding_spin.setRange(0, 400)
        self._padding_spin.setSuffix(" px")
        self._padding_spin.setToolTip("Margen extra alrededor de la captura, para que el resplandor no se recorte")
        self._padding_spin.valueChanged.connect(self._on_padding_changed)
        self._scale_auto = QCheckBox("Escala automatica")
        self._scale_auto.setToolTip("Los trazos se escalan segun el ancho de la captura")
        self._scale_auto.toggled.connect(self._on_scale_auto_toggled)
        self._scale_spin = QDoubleSpinBox()
        self._scale_spin.setRange(MIN_SCALE, MAX_SCALE)
        self._scale_spin.setSingleStep(0.1)
        self._scale_spin.setDecimals(2)
        self._scale_spin.valueChanged.connect(self._on_scale_changed)
        self._crop_info = QLabel()
        self._crop_info.setWordWrap(True)
        self._crop_remove = QPushButton("Quitar recorte")
        self._crop_remove.clicked.connect(lambda: self._c.set_crop(None))
        self._clip_notice = QLabel()
        self._clip_notice.setWordWrap(True)
        self._clip_notice.setStyleSheet("color: #E8B95C;")
        self._clip_btn = QPushButton()
        self._clip_btn.clicked.connect(self._on_add_padding_clicked)
        self._reset_row(form, "Margen extra", self._padding_spin,
                        lambda: self._c.set_padding(0), lambda: self._c.doc is None or self._c.doc.padding == 0)
        form.addRow(self._scale_auto)
        self._reset_row(form, "Escala de trazo", self._scale_spin,
                        lambda: self._c.set_style_scale(None),
                        lambda: self._c.doc is None or self._c.doc.style_scale is None)
        form.addRow(self._crop_info)
        form.addRow(self._crop_remove)
        form.addRow(self._clip_notice)
        form.addRow(self._clip_btn)
        layout.addWidget(self._doc_group)

        self._colors_group = QGroupBox("Colores")
        colors_form = QFormLayout(self._colors_group)
        self._palette_pickers: dict[str, ColorPickerButton] = {}
        for key, label in PALETTE_LABELS.items():
            picker = ColorPickerButton(getattr(brand_palette(), key))
            picker.colorChanged.connect(lambda hex_color, k=key: self._on_palette_color(k, hex_color))
            self._palette_pickers[key] = picker
            reset_label = _ResetLabel(label)
            reset_label.doubleClicked.connect(lambda k=key: self._on_palette_color(k, getattr(brand_palette(), k)))
            colors_form.addRow(reset_label, picker)
        self._restore_btn = QPushButton("Restaurar colores de marca")
        self._restore_btn.setToolTip("Vuelve a los colores de tu marca (por defecto, los de Excel Solutions)")
        self._restore_btn.clicked.connect(self._on_restore_palette)
        colors_form.addRow(self._restore_btn)
        self._brand_btn = QPushButton("Editar colores de marca...")
        self._brand_btn.setToolTip("Cambia los colores de marca por defecto (de Portada y de Anotar)")
        self._brand_btn.clicked.connect(self.editBrandRequested)
        colors_form.addRow(self._brand_btn)
        layout.addWidget(self._colors_group)
        layout.addStretch(1)
        return page

    def _on_palette_color(self, key: str, hex_color: str) -> None:
        if not self._syncing and self._c.doc is not None:
            self._c.set_palette(replace(self._c.doc.palette, **{key: hex_color}))

    def _on_restore_palette(self) -> None:
        self._c.set_palette(brand_palette())

    def apply_brand_palette(self) -> None:
        """Aplica ya los colores de marca a la captura abierta (un paso de deshacer)."""
        if self._c.doc is not None:
            self._on_restore_palette()

    def refresh_brand(self) -> None:
        """La marca cambio: vuelve a calcular lo que depende de ella (p. ej. si 'Restaurar' sirve)."""
        if self._c.doc is not None:
            self._sync_document()

    def _reset_row(
        self,
        form: QFormLayout,
        text: str,
        control: QWidget,
        reset: Callable[[], None],
        is_default: Callable[[], bool],
    ) -> QWidget:
        """Fila de un control con su valor por defecto: doble clic en la etiqueta o el boton
        "restablecer" (que solo se activa si el valor ya no es el de fabrica). Devuelve el
        contenedor de la fila (para mostrarla u ocultarla)."""
        label = _ResetLabel(text)
        label.doubleClicked.connect(reset)
        button = QToolButton()
        button.setText("↺")
        button.setToolTip("Restablecer el valor por defecto")
        button.clicked.connect(reset)
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(control, stretch=1)
        layout.addWidget(button)
        form.addRow(label, container)
        self._resets.append((button, is_default))
        return container

    def _field_row(self, form: QFormLayout, text: str, control: QWidget, field: str, default) -> QWidget:
        """_reset_row para un campo de la anotacion seleccionada; `default` puede ser una
        funcion (cuando el valor de fabrica depende del documento)."""

        def value():
            return default() if callable(default) else default

        def reset() -> None:
            self._c.edit_selected(_merge=False, **{field: value()})   # restablecer es su propio paso

        def is_default() -> bool:
            item = self._c.edit_target()
            return item is None or not hasattr(item, field) or getattr(item, field) == value()

        return self._reset_row(form, text, control, reset, is_default)

    def _glow_rows(self, form: QFormLayout) -> tuple[QSpinBox, QSpinBox, tuple[QWidget, QWidget]]:
        """Intensidad y alcance (grosor) del resplandor de la anotacion seleccionada, en %: 100 % es el de siempre.
        Solo se ven con el resplandor activo (lo decide `_show_glow_rows`)."""
        strength = QSpinBox()
        strength.setRange(round(MIN_GLOW_STRENGTH * 100), round(MAX_GLOW_STRENGTH * 100))
        strength.setSingleStep(5)
        strength.setSuffix(" %")
        strength.setToolTip("Que tan fuerte se ve el resplandor")
        strength.valueChanged.connect(lambda v: self._apply(glow_strength=v / 100))
        size = QSpinBox()
        size.setRange(round(MIN_GLOW_SIZE * 100), round(MAX_GLOW_SIZE * 100))
        size.setSingleStep(10)
        size.setSuffix(" %")
        size.setToolTip("Cuanto se extiende el halo hacia afuera")
        size.valueChanged.connect(lambda v: self._apply(glow_size=v / 100))
        rows = (
            self._field_row(form, "Intensidad", strength, "glow_strength", DEFAULT_GLOW_STRENGTH),
            self._field_row(form, "Grosor del halo", size, "glow_size", DEFAULT_GLOW_SIZE),
        )
        return strength, size, rows

    @staticmethod
    def _sync_glow_rows(form: QFormLayout, spins: tuple[QSpinBox, QSpinBox], rows: tuple[QWidget, QWidget],
                        item, visible: bool) -> None:
        for spin, value in zip(spins, (item.glow_strength, item.glow_size)):
            if spin.value() != round(value * 100):
                spin.setValue(round(value * 100))
        for row in rows:
            form.setRowVisible(row, visible)

    def _fit_page_size(self) -> None:
        """El panel mide lo que la pagina visible (no la mas alta de todas): las demas no cuentan."""
        current = self._pages.currentWidget()
        for index in range(self._pages.count()):
            page = self._pages.widget(index)
            policy = QSizePolicy.Preferred if page is current else QSizePolicy.Ignored
            page.setSizePolicy(policy, policy)
        self._pages.updateGeometry()

    def _refresh_resets(self) -> None:
        for button, is_default in self._resets:
            button.setEnabled(not is_default())

    def _color_row(self, form: QFormLayout, label: str, field: str, reset_value: str | None = None,
                   reset_text: str = "Paleta", reset_tip: str = "Volver al color de la paleta del documento") -> _ColorRow:
        """Fila de color de una anotacion: el campo `field` (None = el de la paleta, o `reset_value` si se da)."""
        row = _ColorRow(reset_text=reset_text, reset_tip=reset_tip, reset_value=reset_value)
        row.changed.connect(lambda value, f=field: self._apply_color(f, value))
        reset_label = _ResetLabel(label)
        reset_label.doubleClicked.connect(lambda f=field, v=reset_value: self._apply_color(f, v))
        form.addRow(reset_label, row)
        return row

    def _on_padding_changed(self, value: int) -> None:
        if not self._syncing:
            self._c.set_padding(value)

    def _on_scale_auto_toggled(self, auto: bool) -> None:
        if self._syncing or self._c.doc is None:
            return
        self._c.set_style_scale(None if auto else round(doc_scale(self._c.doc), 2))

    def _on_scale_changed(self, value: float) -> None:
        if not self._syncing and not self._scale_auto.isChecked():
            self._c.set_style_scale(round(value, 2))

    def _on_add_padding_clicked(self) -> None:
        if self._c.doc is not None:
            self._c.set_padding(required_padding(self._c.doc))

    def _build_crop_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        hint = QLabel(
            "Arrastra sobre la captura para elegir lo que se queda, o mueve las asas del "
            "recuadro. Se puede deshacer; la imagen original no se toca."
        )
        hint.setWordWrap(True)
        self._crop_size = QLabel()
        self._crop_outside = QLabel()
        self._crop_outside.setWordWrap(True)
        self._crop_outside.setStyleSheet("color: #E8B95C;")
        self._crop_remove_tool = QPushButton("Quitar recorte")
        self._crop_remove_tool.clicked.connect(lambda: self._c.set_crop(None))
        done = QPushButton("Listo")
        done.setToolTip("Vuelve a Seleccionar (Esc)")
        done.clicked.connect(lambda: self._c.set_tool(Tool.SELECT))
        for widget in (hint, self._crop_size, self._crop_outside, self._crop_remove_tool, done):
            layout.addWidget(widget)
        layout.addStretch(1)
        return page

    def _highlight_default_opacity(self) -> float:
        """Intensidad de fabrica del resaltador seleccionado: depende de su modo."""
        item = self._c.edit_target()
        if isinstance(item, Highlight) and item.mode is HighlightMode.OVERLAY:
            return HIGHLIGHT_OVERLAY_OPACITY
        return HIGHLIGHT_MARKER_OPACITY

    def _on_highlight_mode(self) -> None:
        """Cambiar de modo ajusta tambien la intensidad (en un solo paso): el modo Translucido
        necesita menos que el Marcador para que se lea el texto."""
        mode = HighlightMode(self._hl_mode.currentData())
        opacity = HIGHLIGHT_OVERLAY_OPACITY if mode is HighlightMode.OVERLAY else HIGHLIGHT_MARKER_OPACITY
        if not self._syncing:
            self._c.edit_selected(_merge=False, mode=mode, opacity=opacity)

    def _reset_highlight_mode(self) -> None:
        self._c.edit_selected(_merge=False, mode=HighlightMode.MARKER, opacity=HIGHLIGHT_MARKER_OPACITY)

    # --- trazo a mano alzada (lapiz y resaltador libre) ---------------------------------------------

    @staticmethod
    def _pen_defaults(mode: PenMode) -> tuple[float, float]:
        """(grosor, opacidad) de fabrica de cada modo: el lapiz es fino y opaco; el resaltador, ancho (y el
        translucido, a media opacidad para que se lea el texto de abajo)."""
        if mode is PenMode.PEN:
            return PEN_WIDTH, 1.0
        return PEN_MARKER_WIDTH, HIGHLIGHT_OVERLAY_OPACITY if mode is PenMode.OVERLAY else HIGHLIGHT_MARKER_OPACITY

    def _selected_pen_default(self, which: int):
        item = self._c.edit_target()
        mode = item.mode if isinstance(item, Stroke) else PenMode.PEN
        return self._pen_defaults(mode)[which]

    def _on_pen_mode_changed(self) -> None:
        """Cambiar de modo (un solo paso): ajusta la opacidad al modo y, al pasar de lapiz a resaltador o al reves,
        tambien el grosor. Entre los dos resaltadores el grosor se conserva."""
        item = self._c.edit_target()
        if self._syncing or not isinstance(item, Stroke):
            return
        mode = PenMode(self._pen_mode.currentData())
        width, opacity = self._pen_defaults(mode)
        changes = {"mode": mode, "opacity": opacity}
        if (item.mode is PenMode.PEN) != (mode is PenMode.PEN):
            changes["width"] = width
        self._c.edit_selected(_merge=False, **changes)

    def _reset_pen_mode(self) -> None:
        self._c.edit_selected(_merge=False, mode=PenMode.PEN, width=PEN_WIDTH, opacity=1.0)

    def _build_stroke_page(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        self._pen_mode = QComboBox()
        for mode, label in PEN_MODE_LABELS.items():
            self._pen_mode.addItem(label, mode.value)
        self._pen_mode.currentIndexChanged.connect(lambda _i: self._on_pen_mode_changed())
        self._reset_row(
            form, "Modo", self._pen_mode, self._reset_pen_mode,
            lambda: not isinstance(self._c.edit_target(), Stroke)
            or (self._c.edit_target().mode is PenMode.PEN and self._c.edit_target().width == PEN_WIDTH
                and self._c.edit_target().opacity == 1.0),
        )
        note = QLabel(
            "Lapiz: trazo opaco. Resaltador: deja el texto negro legible, para capturas claras. "
            "Resaltador translucido: se ve en capturas oscuras."
        )
        note.setWordWrap(True)
        form.addRow(note)
        self._pen_color = self._color_row(form, "Color", "color")
        self._pen_width = QDoubleSpinBox()
        self._pen_width.setRange(MIN_PEN_WIDTH, MAX_PEN_WIDTH)
        self._pen_width.setDecimals(1)
        self._pen_width.setSingleStep(0.5)
        self._pen_width.setSuffix(" px")
        self._pen_width.valueChanged.connect(lambda v: self._apply(width=float(v)))
        self._field_row(form, "Grosor", self._pen_width, "width", lambda: self._selected_pen_default(0))
        self._pen_opacity = QSpinBox()
        self._pen_opacity.setRange(5, 100)
        self._pen_opacity.setSuffix(" %")
        self._pen_opacity.valueChanged.connect(lambda v: self._apply(opacity=v / 100))
        self._field_row(form, "Opacidad", self._pen_opacity, "opacity", lambda: self._selected_pen_default(1))
        self._pen_glow = QCheckBox("Resplandor")
        self._pen_glow.toggled.connect(lambda on: self._apply(glow=on))
        form.addRow(self._pen_glow)
        self._pen_form = form
        self._pen_glow_color = self._color_row(form, "Color del resplandor", "glow_color")
        *self._pen_glow_spins, self._pen_glow_rows = self._glow_rows(form)
        return page

    def _build_highlight_page(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        self._hl_swatches = ColorSwatchRow(HIGHLIGHT_SWATCHES)
        self._hl_swatches.colorPicked.connect(lambda color: self._apply_color("color", color))
        form.addRow("Estandar", self._hl_swatches)
        self._hl_color = self._color_row(form, "Personalizado", "color")
        self._hl_mode = QComboBox()
        for mode, label in HIGHLIGHT_MODE_LABELS.items():
            self._hl_mode.addItem(label, mode.value)
        self._hl_mode.currentIndexChanged.connect(lambda _i: self._on_highlight_mode())
        self._reset_row(
            form, "Modo", self._hl_mode, self._reset_highlight_mode,
            lambda: not isinstance(self._c.edit_target(), Highlight)
            or (self._c.edit_target().mode is HighlightMode.MARKER
                and self._c.edit_target().opacity == HIGHLIGHT_MARKER_OPACITY),
        )
        note = QLabel(
            "Marcador mezcla el color con lo de abajo y deja el texto negro: es para capturas claras. "
            "En capturas oscuras usa Translucido."
        )
        note.setWordWrap(True)
        form.addRow(note)
        self._hl_opacity = QSpinBox()
        self._hl_opacity.setRange(5, 100)
        self._hl_opacity.setSuffix(" %")
        self._hl_opacity.valueChanged.connect(lambda v: self._apply(opacity=v / 100))
        self._field_row(form, "Intensidad", self._hl_opacity, "opacity", self._highlight_default_opacity)
        self._hl_radius = QDoubleSpinBox()
        self._hl_radius.setRange(0.0, MAX_HIGHLIGHT_RADIUS)
        self._hl_radius.setSingleStep(0.5)
        self._hl_radius.setDecimals(1)
        self._hl_radius.setSuffix(" px")
        self._hl_radius.setToolTip("Esquinas redondeadas del resaltador")
        self._hl_radius.valueChanged.connect(lambda v: self._apply(radius=float(v)))
        self._field_row(form, "Esquinas", self._hl_radius, "radius", HIGHLIGHT_RADIUS)
        return page

    def _reset_lens_connector(self) -> None:
        self._c.edit_selected(_merge=False, connector_start=None, connector_end=None)

    def _reset_marker_arrow(self) -> None:
        self._c.edit_selected(_merge=False, arrow=ArrowSide.AUTO, arrow_start=None, arrow_tip=None)

    def _build_marker_page(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        self._marker_box_shape = QComboBox()
        for shape, label in MARKER_SHAPE_LABELS.items():
            self._marker_box_shape.addItem(label, shape.value)
        self._marker_box_shape.setToolTip("Forma del marco: rectangulo, circulo, ovalo u ovalo dibujado a mano")
        self._marker_box_shape.currentIndexChanged.connect(lambda _i: self._on_marker_box_shape_changed())
        self._field_row(form, "Forma", self._marker_box_shape, "shape", MarkerShape.RECT)
        self._marker_angle = QSpinBox()
        self._marker_angle.setRange(0, 359)
        self._marker_angle.setWrapping(True)
        self._marker_angle.setSuffix(" \u00b0")
        self._marker_angle.setToolTip("Giro del ovalo (tambien arrastrando su circulo azul)")
        self._marker_angle.valueChanged.connect(lambda v: self._apply(angle=float(v)))
        self._marker_angle_row = self._field_row(form, "Rotacion", self._marker_angle, "angle", 0.0)
        self._marker_flip = QCheckBox("Invertir (espejo)")
        self._marker_flip.setToolTip("Voltea la brochada: el rabito sale por la izquierda")
        self._marker_flip.toggled.connect(lambda on: self._apply(flip=on))
        form.addRow(self._marker_flip)
        self._marker_arrow = QComboBox()
        for side, label in ARROW_LABELS.items():
            self._marker_arrow.addItem(label, side.value)
        # elegir un lado es pedir la flecha AUTOMATICA de ese lado: suelta la que se movio a mano
        self._marker_arrow.currentIndexChanged.connect(lambda _i: self._on_marker_arrow_side_changed())
        self._marker_glow = QCheckBox("Resplandor")
        self._marker_glow.toggled.connect(lambda on: self._apply(glow=on))
        self._reset_row(
            form, "Lado de la flecha", self._marker_arrow, self._reset_marker_arrow,
            lambda: not isinstance(self._c.edit_target(), Marker)
            or (self._c.edit_target().arrow is ArrowSide.AUTO and not self._c.edit_target().custom_arrow),
        )
        hint = QLabel("Arrastra la punta o la cola de la flecha para alargarla, acortarla o girarla; "
                      "arrastra su cuerpo para moverla.")
        hint.setWordWrap(True)
        self._marker_arrow_hint = hint
        form.addRow(hint)
        self._marker_arrow_reset = QPushButton("Recolocar flecha")
        self._marker_arrow_reset.setToolTip("Devuelve la flecha a la posicion automatica de su lado")
        self._marker_arrow_reset.clicked.connect(self._c.auto_place_selected_arrow)
        form.addRow(self._marker_arrow_reset)
        self._marker_body = QComboBox()
        for body, label in BODY_LABELS.items():
            self._marker_body.addItem(label, body.value)
        self._marker_body.currentIndexChanged.connect(lambda _i: self._on_marker_body_changed())
        self._marker_arrow_rows = [self._field_row(form, "Cuerpo de la flecha", self._marker_body, "arrow_body", ArrowBody.UNIFORM)]
        self._marker_arrow_width = QDoubleSpinBox()
        self._marker_arrow_width.setRange(MIN_LINE_WIDTH, MAX_LINE_WIDTH)
        self._marker_arrow_width.setDecimals(1)
        self._marker_arrow_width.setSingleStep(0.5)
        self._marker_arrow_width.setSuffix(" px")
        self._marker_arrow_width.valueChanged.connect(lambda v: self._apply(arrow_width=float(v)))
        self._marker_arrow_rows.append(self._field_row(
            form, "Grosor de la flecha", self._marker_arrow_width, "arrow_width", lambda: self._marker_factory("arrow_width")))
        self._marker_head_size = QSpinBox()
        self._marker_head_size.setRange(round(MIN_HEAD_SIZE * 100), round(MAX_HEAD_SIZE * 100))
        self._marker_head_size.setSingleStep(10)
        self._marker_head_size.setSuffix(" %")
        self._marker_head_size.setToolTip("Tamano de la punta (100 % = el de siempre para este grosor)")
        self._marker_head_size.valueChanged.connect(lambda v: self._apply(arrow_head_size=v / 100))
        self._marker_arrow_rows.append(self._field_row(
            form, "Tamano de la punta", self._marker_head_size, "arrow_head_size",
            lambda: self._marker_factory("arrow_head_size")))
        self._marker_route = QComboBox()
        for route, label in ARROW_ROUTE_LABELS.items():
            self._marker_route.addItem(label, route.value)
        self._marker_route.setToolTip("Con codo, mueve la punta para que no quede alineada con la cola; el asa del medio dobla la curva o la Z")
        self._marker_route.currentIndexChanged.connect(
            lambda _i: self._apply(arrow_route=ConnectorRoute(self._marker_route.currentData())))
        self._marker_arrow_rows.append(self._field_row(
            form, "Trazado de la flecha", self._marker_route, "arrow_route", ConnectorRoute.STRAIGHT))
        self._marker_bend = QSpinBox()
        self._marker_bend.setRange(-round(MAX_CURVE_BEND * 100), round(MAX_CURVE_BEND * 100))
        self._marker_bend.setSingleStep(5)
        self._marker_bend.setSuffix(" %")
        self._marker_bend.setToolTip("Cuanto se dobla el arco (el signo elige el lado). Tambien se arrastra el asa del medio")
        self._marker_bend.valueChanged.connect(lambda v: self._apply(arrow_curve_bend=v / 100))
        self._marker_bend_row = self._field_row(
            form, "Curvatura", self._marker_bend, "arrow_curve_bend", DEFAULT_CURVE_BEND)
        self._marker_shape = QComboBox()
        self._marker_shape.addItem("L (una esquina)", "l")
        self._marker_shape.addItem("Z (dos esquinas)", "z")
        self._marker_shape.currentIndexChanged.connect(
            lambda _i: self._apply(arrow_elbow_z=self._marker_shape.currentData() == "z"))
        self._marker_shape_row = self._field_row(form, "Forma del codo", self._marker_shape, "arrow_elbow_z", False)
        self._marker_split = QSpinBox()
        self._marker_split.setRange(round(MIN_ELBOW_SPLIT * 100), round(MAX_ELBOW_SPLIT * 100))
        self._marker_split.setSuffix(" %")
        self._marker_split.setToolTip("Donde queda el tramo del medio de la Z; fuera de 0-100 % la Z invierte su direccion")
        self._marker_split.valueChanged.connect(lambda v: self._apply(arrow_elbow_split=v / 100))
        self._marker_split_row = self._field_row(form, "Tramo del medio", self._marker_split, "arrow_elbow_split", 0.5)
        self._marker_vertical_first = QCheckBox("Codo: salir en vertical")
        self._marker_vertical_first.setToolTip(
            "Por defecto el codo sale en horizontal; esto lo invierte (en la Z, el tramo del medio pasa a ser horizontal)")
        self._marker_vertical_first.toggled.connect(lambda on: self._apply(arrow_elbow_vertical_first=on))
        form.addRow(self._marker_vertical_first)
        self._marker_shadow = QCheckBox("Sombra suave en la flecha")
        self._marker_shadow.setToolTip("Una sombra tenue debajo de la flecha (distinta del resplandor) para que parezca flotar")
        self._marker_shadow.toggled.connect(lambda on: self._apply(arrow_shadow=on))
        form.addRow(self._marker_shadow)
        self._marker_shadow_strength = QSpinBox()
        self._marker_shadow_strength.setRange(round(MIN_ARROW_SHADOW * 100), round(MAX_ARROW_SHADOW * 100))
        self._marker_shadow_strength.setSingleStep(10)
        self._marker_shadow_strength.setSuffix(" %")
        self._marker_shadow_strength.valueChanged.connect(lambda v: self._apply(arrow_shadow_strength=v / 100))
        self._marker_shadow_row = self._field_row(
            form, "Intensidad de la sombra", self._marker_shadow_strength, "arrow_shadow_strength", 1.0)
        form.addRow(self._marker_glow)
        self._marker_stroke = self._color_row(form, "Recuadro", "stroke_color")
        self._marker_arrow_color = self._color_row(form, "Flecha", "arrow_color")
        self._marker_glow_color = self._color_row(form, "Resplandor", "glow_color")
        *self._marker_glow_spins, self._marker_glow_rows = self._glow_rows(form)
        self._marker_form = form
        return page

    def _build_arrow_page(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        self._arrow_head_start = self._head_combo("head_start")
        self._field_row(form, "Punta inicial", self._arrow_head_start, "head_start", HeadStyle.NONE)
        self._arrow_head_end = self._head_combo("head_end")
        self._field_row(form, "Punta final", self._arrow_head_end, "head_end", HeadStyle.ARROW)
        self._arrow_body = QComboBox()
        for body, label in BODY_LABELS.items():
            self._arrow_body.addItem(label, body.value)
        self._arrow_body.currentIndexChanged.connect(lambda _i: self._on_arrow_body_changed())
        self._field_row(form, "Cuerpo", self._arrow_body, "body", ArrowBody.UNIFORM)
        self._arrow_style = QComboBox()
        for line_style, label in LINE_STYLE_LABELS.items():
            self._arrow_style.addItem(label, line_style.value)
        self._arrow_style.currentIndexChanged.connect(
            lambda _i: self._apply(line_style=LineStyle(self._arrow_style.currentData()))
        )
        self._field_row(form, "Estilo", self._arrow_style, "line_style", LineStyle.SOLID)
        self._arrow_width = QDoubleSpinBox()
        self._arrow_width.setRange(MIN_LINE_WIDTH, MAX_LINE_WIDTH)
        self._arrow_width.setDecimals(1)
        self._arrow_width.setSingleStep(0.5)
        self._arrow_width.setSuffix(" px")
        self._arrow_width.valueChanged.connect(lambda v: self._apply(width=float(v)))
        self._field_row(form, "Grosor", self._arrow_width, "width", lambda: self._arrow_factory("width"))
        self._arrow_head_size = QSpinBox()
        self._arrow_head_size.setRange(round(MIN_HEAD_SIZE * 100), round(MAX_HEAD_SIZE * 100))
        self._arrow_head_size.setSingleStep(10)
        self._arrow_head_size.setSuffix(" %")
        self._arrow_head_size.setToolTip("Tamano de la punta (100 % = el de siempre para este grosor)")
        self._arrow_head_size.valueChanged.connect(lambda v: self._apply(head_size=v / 100))
        self._field_row(form, "Tamano de la punta", self._arrow_head_size, "head_size", lambda: self._arrow_factory("head_size"))
        self._arrow_route = QComboBox()
        for route, label in ARROW_ROUTE_LABELS.items():
            self._arrow_route.addItem(label, route.value)
        self._arrow_route.currentIndexChanged.connect(
            lambda _i: self._apply(route=ConnectorRoute(self._arrow_route.currentData())))
        self._field_row(form, "Trazado", self._arrow_route, "route", ConnectorRoute.STRAIGHT)
        self._arrow_bend = QSpinBox()
        self._arrow_bend.setRange(-round(MAX_CURVE_BEND * 100), round(MAX_CURVE_BEND * 100))
        self._arrow_bend.setSingleStep(5)
        self._arrow_bend.setSuffix(" %")
        self._arrow_bend.setToolTip("Cuanto se dobla el arco (el signo elige el lado). Tambien se arrastra el asa del medio")
        self._arrow_bend.valueChanged.connect(lambda v: self._apply(curve_bend=v / 100))
        self._arrow_bend_row = self._field_row(form, "Curvatura", self._arrow_bend, "curve_bend", DEFAULT_CURVE_BEND)
        self._arrow_shape = QComboBox()
        self._arrow_shape.addItem("L (una esquina)", "l")
        self._arrow_shape.addItem("Z (dos esquinas)", "z")
        self._arrow_shape.currentIndexChanged.connect(lambda _i: self._apply(elbow_z=self._arrow_shape.currentData() == "z"))
        self._arrow_shape_row = self._field_row(form, "Forma del codo", self._arrow_shape, "elbow_z", False)
        self._arrow_split = QSpinBox()
        self._arrow_split.setRange(round(MIN_ELBOW_SPLIT * 100), round(MAX_ELBOW_SPLIT * 100))
        self._arrow_split.setSuffix(" %")
        self._arrow_split.setToolTip("Donde queda el tramo del medio de la Z; fuera de 0-100 % la Z invierte su direccion")
        self._arrow_split.valueChanged.connect(lambda v: self._apply(elbow_split=v / 100))
        self._arrow_split_row = self._field_row(form, "Tramo del medio", self._arrow_split, "elbow_split", 0.5)
        self._arrow_vertical_first = QCheckBox("Codo: salir en vertical")
        self._arrow_vertical_first.setToolTip(
            "Por defecto el codo sale en horizontal; esto lo invierte (en la Z, el tramo del medio pasa a ser horizontal)")
        self._arrow_vertical_first.toggled.connect(lambda on: self._apply(elbow_vertical_first=on))
        form.addRow(self._arrow_vertical_first)
        self._arrow_shadow = QCheckBox("Sombra suave")
        self._arrow_shadow.setToolTip("Una sombra tenue debajo (distinta del resplandor) para que la flecha parezca flotar")
        self._arrow_shadow.toggled.connect(lambda on: self._apply(shadow=on))
        form.addRow(self._arrow_shadow)
        self._arrow_shadow_strength = QSpinBox()
        self._arrow_shadow_strength.setRange(round(MIN_ARROW_SHADOW * 100), round(MAX_ARROW_SHADOW * 100))
        self._arrow_shadow_strength.setSingleStep(10)
        self._arrow_shadow_strength.setSuffix(" %")
        self._arrow_shadow_strength.valueChanged.connect(lambda v: self._apply(shadow_strength=v / 100))
        self._arrow_shadow_row = self._field_row(
            form, "Intensidad de la sombra", self._arrow_shadow_strength, "shadow_strength", 1.0)
        self._arrow_glow = QCheckBox("Resplandor")
        self._arrow_glow.toggled.connect(lambda on: self._apply(glow=on))
        form.addRow(self._arrow_glow)
        self._arrow_color = self._color_row(form, "Color", "color")
        self._arrow_glow_color = self._color_row(form, "Resplandor", "glow_color")
        *self._arrow_glow_spins, self._arrow_glow_rows = self._glow_rows(form)
        self._arrow_form = form
        return page

    @staticmethod
    def _arrow_factory_for(body: ArrowBody, field: str) -> float:
        """Valor de fabrica del grosor o de la punta segun el CUERPO: la flecha conica (la dinamica) es mas gruesa y de punta mas
        grande que la parejo de siempre, asi que 'restablecer' vuelve al de su tipo."""
        dynamic = body is ArrowBody.TAPERED
        if field == "width":
            return DYNAMIC_ARROW_WIDTH if dynamic else MARKER_STROKE
        return DYNAMIC_HEAD_SIZE if dynamic else 1.0

    def _arrow_factory(self, field: str) -> float:
        item = self._c.selected_item()
        return self._arrow_factory_for(item.body if isinstance(item, Arrow) else ArrowBody.UNIFORM, field)

    def _on_arrow_body_changed(self) -> None:
        """Cambiar el cuerpo es UN paso de deshacer: si el grosor y la punta estaban en el valor de fabrica del cuerpo anterior pasan
        al del nuevo (una flecha parejo de 5 px que se vuelve conica queda de 7 px y punta grande); si ya los habias cambiado a mano,
        se respetan."""
        item = self._c.selected_item()
        if self._syncing or not isinstance(item, Arrow):
            return
        body = ArrowBody(self._arrow_body.currentData())
        changes: dict = {"body": body}
        for field in ("width", "head_size"):
            if getattr(item, field) == self._arrow_factory_for(item.body, field):
                changes[field] = self._arrow_factory_for(body, field)
        self._c.edit_selected(_merge=False, **changes)

    def _on_marker_box_shape_changed(self) -> None:
        """Cambiar la forma del marco tambien la deja como la de los marcos nuevos (Marco y Marco con flecha)."""
        if self._syncing:
            return
        shape = MarkerShape(self._marker_box_shape.currentData())
        self._c.set_marker_shape(shape)
        self._apply(shape=shape)

    def _on_marker_arrow_side_changed(self) -> None:
        """Elegir un lado suelta la flecha movida a mano. Si el marco no tenia flecha y conservaba el estilo viejo
        (parejo, fino, sin sombra), al estrenar flecha recibe la DINAMICA, como la herramienta Marcador."""
        if self._syncing:
            return
        side = ArrowSide(self._marker_arrow.currentData())
        changes: dict = {"arrow": side, "arrow_start": None, "arrow_tip": None}
        item = self._c.edit_target()
        if (
            isinstance(item, Marker)
            and side is not ArrowSide.NONE
            and item.arrow is ArrowSide.NONE
            and item.arrow_body is ArrowBody.UNIFORM
            and item.arrow_width == MARKER_STROKE
            and item.arrow_head_size == 1.0
            and not item.arrow_shadow
        ):
            changes.update(
                arrow_body=ArrowBody.TAPERED, arrow_width=DYNAMIC_ARROW_WIDTH,
                arrow_head_size=DYNAMIC_HEAD_SIZE, arrow_shadow=True,
            )
        self._apply(**changes)

    def _marker_factory(self, field: str) -> float:
        """Valor de fabrica del grosor o la punta de la flecha de un marcador segun su cuerpo (como en `_arrow_factory`)."""
        item = self._c.edit_target()
        body = item.arrow_body if isinstance(item, Marker) else ArrowBody.UNIFORM
        return self._arrow_factory_for(body, "width" if field == "arrow_width" else "head_size")

    def _on_marker_body_changed(self) -> None:
        """Igual que `_on_arrow_body_changed`: un solo paso de deshacer; grosor y punta pasan al valor del cuerpo nuevo solo si
        estaban en el de fabrica del anterior."""
        item = self._c.selected_item()
        if self._syncing or not isinstance(item, Marker):
            return
        body = ArrowBody(self._marker_body.currentData())
        changes: dict = {"arrow_body": body}
        for field, key in (("arrow_width", "width"), ("arrow_head_size", "head_size")):
            if getattr(item, field) == self._arrow_factory_for(item.arrow_body, key):
                changes[field] = self._arrow_factory_for(body, key)
        self._c.edit_selected(_merge=False, **changes)

    def _head_combo(self, field: str) -> QComboBox:
        combo = QComboBox()
        for head, label in HEAD_LABELS.items():
            combo.addItem(label, head.value)
        combo.currentIndexChanged.connect(lambda _i: self._apply(**{field: HeadStyle(combo.currentData())}))
        return combo

    def _build_step_page(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        self._step_number = QSpinBox()
        self._step_number.setRange(1, 999)
        self._step_number.valueChanged.connect(lambda v: self._apply(number=v))
        form.addRow("Numero", self._step_number)
        self._step_numbering = QComboBox()
        for numbering, label in STEP_NUMBERING_LABELS.items():
            self._step_numbering.addItem(label, numbering.value)
        self._step_numbering.setToolTip("Los pasos que pongas despues siguen la serie del ultimo")
        self._step_numbering.currentIndexChanged.connect(
            lambda _i: self._apply(numbering=StepNumbering(self._step_numbering.currentData()))
        )
        self._field_row(form, "Formato", self._step_numbering, "numbering", StepNumbering.NUMBER)
        self._step_shape = QComboBox()
        for shape, label in STEP_SHAPE_LABELS.items():
            self._step_shape.addItem(label, shape.value)
        self._step_shape.currentIndexChanged.connect(
            lambda _i: self._apply(shape=StepShape(self._step_shape.currentData()))
        )
        self._field_row(form, "Forma", self._step_shape, "shape", StepShape.CIRCLE)
        self._step_color = self._color_row(form, "Borde", "color")
        self._step_fill = self._color_row(form, "Relleno", "fill_color")
        self._step_number_color = self._color_row(form, "Color numero", "number_color")
        self._step_size = QDoubleSpinBox()
        self._step_size.setRange(MIN_STEP_SIZE, MAX_STEP_SIZE)
        self._step_size.setDecimals(1)
        self._step_size.setSingleStep(1.0)
        self._step_size.setSuffix(" px")
        self._step_size.setToolTip("Radio del paso (la mitad de su ancho)")
        self._step_size.valueChanged.connect(lambda v: self._apply(size=float(v)))
        self._field_row(form, "Tamano", self._step_size, "size", STEP_RADIUS)
        self._step_number_size = QDoubleSpinBox()
        self._step_number_size.setRange(0.0, MAX_NUMBER_SIZE)
        self._step_number_size.setDecimals(1)
        self._step_number_size.setSingleStep(1.0)
        self._step_number_size.setSuffix(" px")
        self._step_number_size.setSpecialValueText("Auto")
        self._step_number_size.setToolTip("Auto = proporcional al tamano del paso")
        self._step_number_size.valueChanged.connect(lambda v: self._apply(number_size=max(float(v), MIN_NUMBER_SIZE) if v > 0 else None))
        self._field_row(form, "Tam. numero", self._step_number_size, "number_size", None)
        self._step_stroke = QDoubleSpinBox()
        self._step_stroke.setRange(MIN_STEP_STROKE, MAX_STEP_STROKE)
        self._step_stroke.setDecimals(1)
        self._step_stroke.setSingleStep(0.5)
        self._step_stroke.setSuffix(" px")
        self._step_stroke.valueChanged.connect(lambda v: self._apply(border_width=float(v)))
        self._field_row(form, "Grosor borde", self._step_stroke, "border_width", STEP_STROKE)
        self._step_glow = QCheckBox("Resplandor")
        self._step_glow.toggled.connect(lambda on: self._apply(glow=on))
        form.addRow(self._step_glow)
        self._step_form = form
        self._step_glow_color = self._color_row(form, "Color", "glow_color")
        *self._step_glow_spins, self._step_glow_rows = self._glow_rows(form)
        return page

    def _build_multi_page(self) -> QWidget:
        """Varias anotaciones de TIPOS DISTINTOS: lo que se puede hacer con el conjunto (alinear y distribuir, que viven en la
        barra compartida). Si son del mismo tipo se muestran sus propiedades y el formato se cambia a todas a la vez."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        self._multi_count = QLabel()
        font = self._multi_count.font()
        font.setBold(True)
        self._multi_count.setFont(font)
        hint = QLabel(
            "Arrastra una para mover todas juntas. Ctrl o Shift + clic suma o quita; arrastrar sobre un hueco dibuja "
            "un rectangulo que selecciona lo que toca; Ctrl + A las selecciona todas; Suprimir las borra."
        )
        hint.setWordWrap(True)
        layout.addWidget(self._multi_count)
        layout.addWidget(hint)
        layout.addStretch(1)
        return page

    def _build_align_strip(self) -> QWidget:
        """Alinear: visible con una o mas anotaciones seleccionadas. Con una (o eligiendo "Imagen") se alinea contra los
        bordes y el centro de la imagen; con varias, por defecto contra la caja que las envuelve."""
        strip = QGroupBox("Alinear")
        column = QVBoxLayout(strip)
        row = QHBoxLayout()
        self._align_buttons: dict[Align, QToolButton] = {}
        for mode, tip in ALIGN_TIPS.items():
            button = self._tool_button(align_icon(mode), tip)
            button.clicked.connect(lambda _checked=False, m=mode: self._on_align_clicked(m))
            row.addWidget(button)
            self._align_buttons[mode] = button
        row.addStretch(1)
        column.addLayout(row)
        self._align_target = QComboBox()
        self._align_target.addItem("Respecto a la seleccion", "selection")
        self._align_target.addItem("Respecto a la imagen", "image")
        self._align_target.currentIndexChanged.connect(lambda _i: self._sync_align_strip())
        column.addWidget(self._align_target)
        self._align_note = QLabel()
        self._align_note.setWordWrap(True)
        column.addWidget(self._align_note)
        self._distribute_buttons: dict[Distribute, QToolButton] = {}
        self._distribute_box = QGroupBox("Distribuir (3 o mas)")
        distribute_row = QHBoxLayout(self._distribute_box)
        for axis, tip in DISTRIBUTE_TIPS.items():
            button = self._tool_button(distribute_icon(axis), tip)
            button.clicked.connect(lambda _checked=False, a=axis: self._c.distribute_selected(a))
            distribute_row.addWidget(button)
            self._distribute_buttons[axis] = button
        distribute_row.addStretch(1)
        column.addWidget(self._distribute_box)
        return strip

    def _on_align_clicked(self, mode: Align) -> None:
        self._c.align_selected(mode, to_image=self._align_target.currentData() == "image")

    def _sync_align_strip(self) -> None:
        count = len(self._c.selected_ids)
        crop = self._c.tool is Tool.CROP
        self._align_strip.setVisible(count >= 1 and not crop and self._c.doc is not None)
        self._align_target.setVisible(count >= 2)
        self._distribute_box.setVisible(count >= 2)
        for button in self._distribute_buttons.values():
            button.setEnabled(self._c.can_distribute())
        to_image = count == 1 or self._align_target.currentData() == "image"
        for button in self._align_buttons.values():
            button.setEnabled(self._c.can_align(to_image))
        self._align_note.setText(
            "Contra los bordes y el centro de la imagen." if to_image
            else "Contra la caja que envuelve a todas las seleccionadas."
        )

    @staticmethod
    def _tool_button(icon, tip: str) -> QToolButton:
        button = QToolButton()
        button.setIcon(icon)
        button.setIconSize(QSize(20, 20))
        button.setToolTip(tip)
        button.setAutoRaise(False)
        return button

    def _build_icon_page(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        self._icon_kind = QComboBox()
        for kind, label in ICON_LABELS.items():
            self._icon_kind.addItem(icon_for(kind), label, kind.value)
        self._icon_kind.currentIndexChanged.connect(self._on_icon_kind_changed)
        form.addRow("Icono", self._icon_kind)
        self._icon_style = QComboBox()
        for icon_style, label in ICON_STYLE_LABELS.items():
            self._icon_style.addItem(label, icon_style.value)
        self._icon_style.currentIndexChanged.connect(self._on_icon_style_changed)
        self._field_row(form, "Estilo", self._icon_style, "style", IconStyle.SEAL)
        self._icon_color = self._color_row(form, "Color", "color")
        self._icon_glyph_color = self._color_row(form, "Simbolo", "glyph_color")
        self._icon_size = QDoubleSpinBox()
        self._icon_size.setRange(MIN_ICON_SIZE, MAX_ICON_SIZE)
        self._icon_size.setDecimals(1)
        self._icon_size.setSingleStep(1.0)
        self._icon_size.setSuffix(" px")
        self._icon_size.setToolTip("Radio del icono (la mitad de su ancho)")
        self._icon_size.valueChanged.connect(lambda v: self._apply(size=float(v)))
        self._field_row(form, "Tamano", self._icon_size, "size", ICON_RADIUS)
        self._icon_ring = QCheckBox("Borde blanco")
        self._icon_ring.setToolTip("Un borde blanco fino para que se vea sobre cualquier captura, clara u oscura")
        self._icon_ring.toggled.connect(lambda on: self._apply(ring=on))
        form.addRow(self._icon_ring)
        self._icon_glow = QCheckBox("Resplandor")
        self._icon_glow.toggled.connect(lambda on: self._apply(glow=on))
        form.addRow(self._icon_glow)
        self._icon_form = form
        self._icon_glow_color = self._color_row(form, "Color del resplandor", "glow_color")
        *self._icon_glow_spins, self._icon_glow_rows = self._glow_rows(form)
        return page

    def _build_emoji_page(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        self._emoji_button = QToolButton()   # muestra el emoji del sello; abre el selector (cambia el del sello seleccionado)
        self._emoji_button.setFont(emoji_font(20))
        self._emoji_button.setToolTip("Cambia el emoji de este sello")
        self._emoji_dialog = EmojiPickerDialog(self)
        self._emoji_picker = self._emoji_dialog.picker
        self._emoji_picker.chosen.connect(self._on_emoji_chosen)
        self._emoji_button.clicked.connect(lambda: self._emoji_dialog.show_below(self._emoji_button))
        form.addRow("Emoji", self._emoji_button)
        self._emoji_size = QDoubleSpinBox()
        self._emoji_size.setRange(MIN_EMOJI_SIZE, MAX_EMOJI_SIZE)
        self._emoji_size.setDecimals(1)
        self._emoji_size.setSingleStep(2.0)
        self._emoji_size.setSuffix(" px")
        self._emoji_size.setToolTip("Radio del sello (la mitad de su ancho)")
        self._emoji_size.valueChanged.connect(lambda v: self._apply(size=float(v)))
        self._field_row(form, "Tamano", self._emoji_size, "size", EMOJI_SIZE)
        self._emoji_flip = QCheckBox("Invertir (espejo horizontal)")
        self._emoji_flip.setToolTip("Voltea el emoji a la izquierda/derecha (tambien arrastrando el circulo azul de su lado al otro lado)")
        self._emoji_flip.toggled.connect(lambda on: self._apply(flip=on))
        form.addRow(self._emoji_flip)
        self._emoji_shadow = QCheckBox("Sombra suave")
        self._emoji_shadow.toggled.connect(lambda on: self._apply(shadow=on))
        form.addRow(self._emoji_shadow)
        self._emoji_shadow_strength = QSpinBox()
        self._emoji_shadow_strength.setRange(round(MIN_ARROW_SHADOW * 100), round(MAX_ARROW_SHADOW * 100))
        self._emoji_shadow_strength.setSingleStep(10)
        self._emoji_shadow_strength.setSuffix(" %")
        self._emoji_shadow_strength.valueChanged.connect(lambda v: self._apply(shadow_strength=v / 100))
        self._emoji_shadow_row = self._field_row(form, "Intensidad de la sombra", self._emoji_shadow_strength, "shadow_strength", 1.0)
        self._emoji_form = form
        return page

    def _on_emoji_chosen(self, char: str) -> None:
        self._emoji_dialog.close()
        if not self._syncing:
            self._c.edit_selected(_merge=False, char=char)

    def _on_icon_kind_changed(self) -> None:
        if self._syncing:
            return
        kind = IconKind(self._icon_kind.currentData())
        self._c.edit_selected(_merge=False, kind=kind)
        if kind not in (IconKind.CHECK, IconKind.CROSS):   # esos dos tienen su propio boton
            self._c.set_icon_defaults(kind=kind)

    def _on_icon_style_changed(self) -> None:
        if self._syncing:
            return
        icon_style = IconStyle(self._icon_style.currentData())
        self._c.edit_selected(_merge=False, style=icon_style)
        self._c.set_icon_defaults(style=icon_style)   # los siguientes se colocan con este estilo

    def _build_text_page(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        self._text_edit = QPlainTextEdit()
        self._text_edit.setTabChangesFocus(True)   # TAB pasa al siguiente campo en vez de meter un tabulador
        self._text_edit.setFixedHeight(84)
        self._text_edit.textChanged.connect(lambda: self._apply(text=self._text_edit.toPlainText()))

        self._text_preset = QComboBox()
        self._text_preset.addItem("Elegir preset...", None)
        for key, label in PRESET_LABELS.items():
            self._text_preset.addItem(label, key)
        self._text_preset.activated.connect(self._on_preset_chosen)

        self._text_size = QSpinBox()
        self._text_size.setRange(8, 300)
        self._text_size.valueChanged.connect(lambda v: self._apply(size=float(v)))
        self._text_bold = QCheckBox("Negrita")
        self._text_bold.toggled.connect(lambda on: self._apply(bold=on))
        self._text_align = QComboBox()
        for align, label in ALIGN_LABELS.items():
            self._text_align.addItem(label, align.value)
        self._text_align.currentIndexChanged.connect(
            lambda _i: self._apply(align=TextAlign(self._text_align.currentData()))
        )

        # color de la letra: su valor de fabrica es el de marca (no hay "paleta" para el texto)
        self._text_color = _ColorRow(reset_text="Marca", reset_tip=f"Volver al color de letra de marca ({CREAM})")
        self._text_color.changed.connect(lambda value: self._apply_color("color", value or CREAM))
        text_color_label = _ResetLabel("Color letra")
        text_color_label.doubleClicked.connect(lambda: self._apply_color("color", CREAM))
        self._text_opacity = QSpinBox()
        self._text_opacity.setRange(0, 100)
        self._text_opacity.setSuffix(" %")
        self._text_opacity.setToolTip("Opacidad de toda la etiqueta (letra, fondo y borde)")
        self._text_opacity.valueChanged.connect(lambda v: self._apply(opacity=v / 100))

        form.addRow(self._text_edit)
        form.addRow("Estilo", self._text_preset)
        form.addRow(text_color_label, self._text_color)
        self._field_row(form, "Opacidad", self._text_opacity, "opacity", TEXT_DEFAULT_OPACITY)
        self._field_row(form, "Tamano", self._text_size, "size", _TEXT_DEFAULT_SIZE)
        form.addRow(self._text_bold)
        self._field_row(form, "Alineacion", self._text_align, "align", TextAlign.LEFT)
        self._text_form = form
        return page

    def _build_redaction_page(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        self._redaction_block = QSpinBox()
        self._redaction_block.setRange(2, 200)
        self._redaction_block.valueChanged.connect(lambda v: self._apply(block=v))
        self._field_row(form, "Tamano del bloque", self._redaction_block, "block",
                        lambda: max(6, round(DEFAULT_REDACTION_BLOCK * self._c.scale())))
        note = QLabel("El pixelado es irreversible en la imagen exportada.")
        note.setWordWrap(True)
        form.addRow(note)
        return page

    def _build_bracket_page(self) -> QWidget:
        """Llave, corchete, parentesis y cota (`Bracket`): forma, lado y altura del pico, trazo, y lo que lleva en el pico."""
        page = QWidget()
        form = QFormLayout(page)
        self._br_kind = QComboBox()
        for kind, label in BRACKET_KIND_LABELS.items():
            self._br_kind.addItem(label, kind.value)
        self._br_kind.currentIndexChanged.connect(lambda _i: self._on_bracket_kind_changed())
        self._field_row(form, "Forma", self._br_kind, "kind", BracketKind.BRACE)
        self._br_depth = QDoubleSpinBox()
        self._br_depth.setRange(MIN_BRACKET_DEPTH, MAX_BRACKET_DEPTH)
        self._br_depth.setDecimals(0)
        self._br_depth.setSuffix(" px")
        self._br_depth.setToolTip("Altura del pico respecto al tramo. Tambien se arrastra el asa del pico")
        self._br_depth.valueChanged.connect(lambda v: self._apply(depth=float(v)))
        self._field_row(form, "Profundidad", self._br_depth, "depth", self._bracket_default_depth)
        self._br_flip = QCheckBox("Invertir lado")
        self._br_flip.setToolTip("El pico pasa al otro lado del tramo (tambien arrastrando su asa al otro lado)")
        self._br_flip.toggled.connect(lambda on: self._apply(flip=on))
        form.addRow(self._br_flip)
        self._br_width = QDoubleSpinBox()
        self._br_width.setRange(MIN_LINE_WIDTH, MAX_LINE_WIDTH)
        self._br_width.setDecimals(1)
        self._br_width.setSingleStep(0.5)
        self._br_width.setSuffix(" px")
        self._br_width.valueChanged.connect(lambda v: self._apply(width=float(v)))
        self._field_row(form, "Grosor", self._br_width, "width", BRACKET_WIDTH)
        self._br_color = self._color_row(form, "Color", "color")
        self._br_glow = QCheckBox("Resplandor")
        self._br_glow.toggled.connect(lambda on: self._apply(glow=on))
        form.addRow(self._br_glow)
        self._br_glow_color = self._color_row(form, "Resplandor", "glow_color")
        *self._br_glow_spins, self._br_glow_rows = self._glow_rows(form)
        # lo que lleva el pico: nada, un texto o un icono (el texto se conserva aunque se apague)
        self._br_tip = QComboBox()
        for tip, label in TIP_LABELS.items():
            self._br_tip.addItem(label, tip.value)
        self._br_tip.setToolTip("Lo que va junto al pico: un texto (Total, Error, Paso 1...), un icono, o nada")
        self._br_tip.currentIndexChanged.connect(lambda _i: self._apply(tip=TipContent(self._br_tip.currentData())))
        self._field_row(form, "En el pico", self._br_tip, "tip", TipContent.NONE)
        self._br_label = QComboBox()
        self._br_label.setEditable(True)
        self._br_label.setInsertPolicy(QComboBox.NoInsert)
        self._br_label.addItems(list(BRACKET_QUICK_TEXTS))
        self._br_label.lineEdit().setPlaceholderText("Escribe o elige un texto")
        self._br_label.setToolTip("Elige un texto rapido o escribe el tuyo. En una cota, vacio = su medida")
        self._br_label.editTextChanged.connect(lambda text: self._apply(label=text))
        self._br_label_row = self._field_row(form, "Texto", self._br_label, "label", "")
        self._br_preset = QComboBox()
        for key, label in PRESET_LABELS.items():
            self._br_preset.addItem(label, key)
        self._br_preset.currentIndexChanged.connect(lambda _i: self._apply(label_preset=self._br_preset.currentData()))
        self._br_preset_row = self._field_row(form, "Estilo del texto", self._br_preset, "label_preset", "alerta2")
        self._br_label_size = QSpinBox()
        self._br_label_size.setRange(round(MIN_LABEL_SIZE), round(MAX_LABEL_SIZE))
        self._br_label_size.setSuffix(" px")
        self._br_label_size.valueChanged.connect(lambda v: self._apply(label_size=float(v)))
        self._br_label_size_row = self._field_row(form, "Tamano del texto", self._br_label_size, "label_size", BRACKET_LABEL_SIZE)
        self._br_label_opacity = QSpinBox()
        self._br_label_opacity.setRange(0, 100)
        self._br_label_opacity.setSuffix(" %")
        self._br_label_opacity.setToolTip("Opacidad de toda la etiqueta del pico (letra, fondo y borde)")
        self._br_label_opacity.valueChanged.connect(lambda v: self._apply(label_opacity=v / 100))
        self._br_label_opacity_row = self._field_row(
            form, "Opacidad del texto", self._br_label_opacity, "label_opacity", TEXT_DEFAULT_OPACITY)
        self._br_icon = QComboBox()
        for kind, label in ICON_LABELS.items():
            self._br_icon.addItem(icon_for(kind), label, kind.value)
        self._br_icon.currentIndexChanged.connect(lambda _i: self._apply(tip_icon=IconKind(self._br_icon.currentData())))
        self._br_icon_row = self._field_row(form, "Icono", self._br_icon, "tip_icon", IconKind.CHECK)
        self._br_icon_size = QSpinBox()
        self._br_icon_size.setRange(round(MIN_TIP_ICON_SIZE), round(MAX_TIP_ICON_SIZE))
        self._br_icon_size.setSuffix(" px")
        self._br_icon_size.valueChanged.connect(lambda v: self._apply(tip_icon_size=float(v)))
        self._br_icon_size_row = self._field_row(form, "Tamano del icono", self._br_icon_size, "tip_icon_size", DEFAULT_TIP_ICON_SIZE)
        self._br_form = form
        return page

    def _bracket_default_depth(self) -> float:
        item = self._c.selected_item()
        return bracket_geometry.default_depth(item.start, item.end) if isinstance(item, Bracket) else 28.0

    def _on_bracket_kind_changed(self) -> None:
        """Cambiar la forma de una llave tambien la deja como la de las nuevas."""
        if self._syncing:
            return
        kind = BracketKind(self._br_kind.currentData())
        self._c.bracket_kind = kind
        self._apply(kind=kind)

    def _build_image_page(self) -> QWidget:
        """Imagen pegada encima de la captura (Ctrl+Shift+V)."""
        page = QWidget()
        form = QFormLayout(page)
        self._img_info = QLabel()
        self._img_info.setWordWrap(True)
        form.addRow(self._img_info)
        self._img_real = QPushButton("Tamano real (1:1)")
        self._img_real.setToolTip("Vuelve a su tamano original, que es como se ve mas nitida")
        self._img_real.clicked.connect(self._c.reset_overlay_size)
        form.addRow(self._img_real)
        order_row = QWidget()
        order_layout = QHBoxLayout(order_row)
        order_layout.setContentsMargins(0, 0, 0, 0)
        self._img_front = QPushButton("Al frente")
        self._img_front.setToolTip("Por encima de las demas imagenes pegadas (siempre quedan debajo de las anotaciones)")
        self._img_front.clicked.connect(lambda: self._c.reorder_selected(Order.FRONT))
        self._img_back = QPushButton("Atras")
        self._img_back.setToolTip("Por debajo de las demas imagenes pegadas")
        self._img_back.clicked.connect(lambda: self._c.reorder_selected(Order.BACK))
        order_layout.addWidget(self._img_front)
        order_layout.addWidget(self._img_back)
        form.addRow(order_row)
        self._img_opacity = QSpinBox()
        self._img_opacity.setRange(5, 100)
        self._img_opacity.setSuffix(" %")
        self._img_opacity.valueChanged.connect(lambda v: self._apply(opacity=v / 100))
        self._field_row(form, "Opacidad", self._img_opacity, "opacity", 1.0)
        self._img_corner = QDoubleSpinBox()
        self._img_corner.setRange(0.0, MAX_OVERLAY_CORNER)
        self._img_corner.setDecimals(0)
        self._img_corner.setSuffix(" px")
        self._img_corner.valueChanged.connect(lambda v: self._apply(corner=float(v)))
        self._field_row(form, "Esquinas", self._img_corner, "corner", 0.0)
        self._img_border = QCheckBox("Borde fino")
        self._img_border.toggled.connect(lambda on: self._apply(border=on))
        form.addRow(self._img_border)
        self._img_shadow = QCheckBox("Sombra flotante")
        self._img_shadow.setToolTip("Sombra suave hacia abajo, como la de los menus de Windows 11")
        self._img_shadow.toggled.connect(lambda on: self._apply(shadow=on))
        form.addRow(self._img_shadow)
        self._img_shadow_strength = QSpinBox()
        self._img_shadow_strength.setRange(round(MIN_SHADOW_STRENGTH * 100), round(MAX_SHADOW_STRENGTH * 100))
        self._img_shadow_strength.setSuffix(" %")
        self._img_shadow_strength.valueChanged.connect(lambda v: self._apply(shadow_strength=v / 100))
        self._img_strength_row = self._field_row(form, "Intensidad", self._img_shadow_strength, "shadow_strength", 1.0)
        self._img_form = form
        note = QLabel(
            "Arrastra una esquina para redimensionar sin deformarla (Mayus mientras arrastras: libre). "
            "Al reducirla se ve nitida; al agrandarla pasa de 100 % se suaviza: ningun programa inventa los pixeles que faltan. "
            "Pixelar, Lupa y Foco tambien actuan sobre lo pegado."
        )
        note.setWordWrap(True)
        form.addRow(note)
        return page

    def _build_focus_page(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        self._focus_dim = QSpinBox()
        self._focus_dim.setRange(0, round(MAX_FOCUS_DIM * 100))
        self._focus_dim.setSuffix(" %")
        self._focus_dim.valueChanged.connect(lambda v: self._apply(dim=v / 100))
        self._field_row(form, "Oscurecer", self._focus_dim, "dim", FOCUS_DIM)
        self._focus_blur = QDoubleSpinBox()
        self._focus_blur.setRange(0.0, MAX_FOCUS_BLUR)
        self._focus_blur.setDecimals(1)
        self._focus_blur.setSingleStep(1.0)
        self._focus_blur.setSuffix(" px")
        self._focus_blur.valueChanged.connect(lambda v: self._apply(blur=float(v)))
        self._field_row(form, "Desenfocar", self._focus_blur, "blur", 0.0)
        self._focus_corner = QDoubleSpinBox()
        self._focus_corner.setRange(0.0, MAX_FOCUS_CORNER)
        self._focus_corner.setDecimals(0)
        self._focus_corner.setSuffix(" px")
        self._focus_corner.valueChanged.connect(lambda v: self._apply(corner=float(v)))
        self._field_row(form, "Esquinas", self._focus_corner, "corner", 0.0)
        note = QLabel(
            "La zona se queda nitida y todo lo demas se oscurece y/o se desenfoca. Solo hay un foco por captura: "
            "dibujar otro reemplaza al actual. Las lupas siguen viendose claras. "
            "OJO: desenfocar NO oculta datos confidenciales (con un poco de trabajo se pueden recuperar); "
            "para anonimizar usa Pixelar."
        )
        note.setWordWrap(True)
        form.addRow(note)
        return page

    def _build_lens_page(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        self._lens_zoom = QDoubleSpinBox()
        self._lens_zoom.setRange(MIN_ZOOM, MAX_ZOOM)
        self._lens_zoom.setSingleStep(0.25)
        self._lens_zoom.setDecimals(2)
        self._lens_zoom.setSuffix(" x")
        self._lens_zoom.valueChanged.connect(lambda v: self._apply(zoom=float(v)))
        self._lens_warning = QLabel(
            "Con zoom alto el texto de una captura se ve borroso. Para texto legible, "
            "captura con mas zoom en Excel."
        )
        self._lens_warning.setWordWrap(True)
        self._lens_warning.setStyleSheet("color: #E8B95C;")
        self._lens_warning.setVisible(False)
        self._lens_shape = QComboBox()
        for shape, label in LENS_SHAPE_LABELS.items():
            self._lens_shape.addItem(label, shape.value)
        self._lens_shape.currentIndexChanged.connect(
            lambda _i: self._apply(shape=LensShape(self._lens_shape.currentData()))
        )
        self._lens_connector = QCheckBox("Conector entre origen y lente")
        self._lens_connector.toggled.connect(lambda on: self._apply(connector=on))
        replace_btn = QPushButton("Recolocar lupa")
        replace_btn.setToolTip("Coloca el lente en el lado con mas espacio, sin cubrir su origen")
        replace_btn.clicked.connect(self._c.auto_place_selected_lens)
        self._field_row(form, "Zoom", self._lens_zoom, "zoom", 2.0)
        form.addRow(self._lens_warning)
        self._field_row(form, "Forma", self._lens_shape, "shape", LensShape.ROUNDED)
        self._lens_corner = QSpinBox()
        self._lens_corner.setRange(0, 50)
        self._lens_corner.setSuffix(" %")
        self._lens_corner.setToolTip("0 = esquinas rectas; 50 = tan redondeadas que parece una capsula")
        self._lens_corner.valueChanged.connect(lambda v: self._apply(corner=v / 100))
        self._lens_corner_row = self._field_row(form, "Esquinas", self._lens_corner, "corner", DEFAULT_LENS_CORNER)
        self._lens_form = form
        form.addRow(self._lens_connector)

        self._section(form, "Marco del lente")
        self._lens_frame = self._color_row(form, "Color", "frame_color")
        self._lens_frame_width = QDoubleSpinBox()
        self._lens_frame_width.setRange(MIN_LENS_FRAME_WIDTH, MAX_LENS_FRAME_WIDTH)
        self._lens_frame_width.setSingleStep(0.5)
        self._lens_frame_width.setDecimals(1)
        self._lens_frame_width.setSuffix(" px")
        self._lens_frame_width.setToolTip("Grosor del borde del lente; en la zona de origen y el conector, Auto = la mitad")
        self._lens_frame_width.valueChanged.connect(lambda v: self._apply(frame_width=float(v)))
        self._field_row(form, "Grosor", self._lens_frame_width, "frame_width", DEFAULT_LENS_FRAME_WIDTH)
        self._lens_frame_style = self._line_style_combo("frame_style")
        self._field_row(form, "Estilo", self._lens_frame_style, "frame_style", LineStyle.SOLID)

        self._section(form, "Zona de origen")
        self._lens_source_color = self._color_row(form, "Color", "source_color")
        self._lens_source_width = self._part_width_spin("source_width")
        self._field_row(form, "Grosor", self._lens_source_width, "source_width", None)
        self._lens_source_style = self._line_style_combo("source_style")
        self._field_row(form, "Estilo", self._lens_source_style, "source_style", LineStyle.DASHED)

        self._lens_connector_header = self._section(form, "Conector")
        self._lens_connector_color = self._color_row(
            form, "Color", "connector_color", reset_value=RED, reset_text="Default",
            reset_tip=f"Volver al color de conector por defecto ({RED})")
        self._lens_connector_width = self._part_width_spin("connector_width")
        self._lens_connector_width_row = self._field_row(form, "Grosor", self._lens_connector_width, "connector_width", None)
        self._lens_connector_style = self._line_style_combo("connector_style")
        self._lens_connector_style_row = self._field_row(form, "Estilo", self._lens_connector_style, "connector_style", LineStyle.SOLID)
        self._lens_connector_route = QComboBox()
        for route, label in CONNECTOR_ROUTE_LABELS.items():
            self._lens_connector_route.addItem(label, route.value)
        self._lens_connector_route.currentIndexChanged.connect(
            lambda _i: self._apply(connector_route=ConnectorRoute(self._lens_connector_route.currentData())))
        self._lens_connector_route_row = self._field_row(
            form, "Trazado", self._lens_connector_route, "connector_route", ConnectorRoute.ELBOW)
        self._lens_connector_reset = QPushButton("Recolocar conector")
        self._lens_connector_reset.setToolTip(
            "Devuelve el conector a su posicion automatica. Para moverlo, arrastra los circulos azules de sus extremos.")
        self._lens_connector_reset.clicked.connect(self._reset_lens_connector)
        form.addRow(self._lens_connector_reset)

        self._section(form, "Resplandor")
        self._lens_glow = QCheckBox("Resplandor del lente")
        self._lens_glow.toggled.connect(lambda on: self._apply(glow=on))
        form.addRow(self._lens_glow)
        self._lens_connector_glow = QCheckBox("Resplandor del conector")
        self._lens_connector_glow.toggled.connect(lambda on: self._apply(connector_glow=on))
        form.addRow(self._lens_connector_glow)
        self._lens_glow_color = self._color_row(form, "Color", "glow_color")
        *self._lens_glow_spins, self._lens_glow_rows = self._glow_rows(form)
        form.addRow(replace_btn)
        self._lens_replace_btn = replace_btn
        return page

    @staticmethod
    def _section(form: QFormLayout, text: str) -> QLabel:
        """Titulo de un grupo de controles dentro de un formulario."""
        label = QLabel(text)
        font = label.font()
        font.setBold(True)
        label.setFont(font)
        label.setContentsMargins(0, 8, 0, 0)
        form.addRow(label)
        return label

    def _line_style_combo(self, field: str) -> QComboBox:
        combo = QComboBox()
        for line_style, label in LINE_STYLE_LABELS.items():
            combo.addItem(label, line_style.value)
        combo.currentIndexChanged.connect(lambda _i: self._apply(**{field: LineStyle(combo.currentData())}))
        return combo

    def _part_width_spin(self, field: str) -> QDoubleSpinBox:
        """Grosor propio de una parte de la lupa; 0 = Auto (la mitad del grosor del marco)."""
        spin = QDoubleSpinBox()
        spin.setRange(0.0, MAX_LENS_PART_WIDTH)
        spin.setSingleStep(0.5)
        spin.setDecimals(1)
        spin.setSuffix(" px")
        spin.setSpecialValueText("Auto")
        spin.setToolTip("Auto = la mitad del grosor del marco del lente")
        spin.valueChanged.connect(
            lambda v: self._apply(**{field: max(float(v), MIN_LENS_PART_WIDTH) if v > 0 else None})
        )
        return spin

    # ------------------------------------------------------------------
    # Edicion y sincronizacion
    # ------------------------------------------------------------------

    def _apply(self, **changes) -> None:
        if not self._syncing:
            self._c.edit_selected(**changes)

    def _apply_color(self, field: str, value: str | None) -> None:
        """Un color elegido en el dialogo es una decision completa: su propio paso de deshacer."""
        if not self._syncing:
            self._c.edit_selected(_merge=False, **{field: value})

    def _on_preset_chosen(self, index: int) -> None:
        key = self._text_preset.itemData(index)
        if key:
            if not self._syncing:  # elegir un preset es una decision completa: su propio paso
                self._c.edit_selected(_merge=False, **{"border_width": 2.5, **TEXT_PRESETS[key]})
        self._text_preset.setCurrentIndex(0)

    def focus_text(self) -> None:
        self._text_edit.setFocus()
        self._text_edit.selectAll()

    def sync(self) -> None:
        """Muestra la pagina de la anotacion seleccionada con sus valores. No
        reescribe un control que ya tiene el valor (asi no se pierde el cursor
        mientras se escribe)."""
        item = self._c.edit_target()
        group = len(self._c.selected_ids) >= 2 and item is not None   # varias del mismo tipo: se editan juntas
        pal = self._c.doc.palette if self._c.doc is not None else brand_palette()
        self._syncing = True
        try:
            if self._c.tool is Tool.CROP and self._c.doc is not None:
                self._pages.setCurrentIndex(_PAGE_CROP)
                self._title.setText("Recortar")
            elif len(self._c.selected_ids) >= 2 and item is None:
                self._pages.setCurrentIndex(_PAGE_MULTI)
                self._title.setText("Seleccion multiple")
                self._multi_count.setText(f"{len(self._c.selected_ids)} anotaciones seleccionadas")
            elif isinstance(item, Marker):
                self._pages.setCurrentIndex(_PAGE_MARKER)
                self._title.setText("Marcador")
                self._set_combo(self._marker_box_shape, item.shape.value)
                if self._marker_angle.value() != round(item.angle) % 360:
                    self._marker_angle.setValue(round(item.angle) % 360)
                self._marker_flip.setChecked(item.flip)
                self._marker_form.setRowVisible(self._marker_angle_row, item.shape in (MarkerShape.OVAL, MarkerShape.SKETCH_OVAL))
                self._marker_form.setRowVisible(self._marker_flip, item.shape is MarkerShape.SKETCH_OVAL)
                self._set_combo(self._marker_arrow, item.arrow.value)
                self._marker_arrow_reset.setVisible(item.custom_arrow and not group)
                self._marker_arrow_hint.setVisible(item.arrow is not ArrowSide.NONE)
                self._marker_glow.setChecked(item.glow)
                has_arrow = item.arrow is not ArrowSide.NONE
                self._set_combo(self._marker_body, item.arrow_body.value)
                if abs(self._marker_arrow_width.value() - item.arrow_width) > 1e-9:
                    self._marker_arrow_width.setValue(item.arrow_width)
                if self._marker_head_size.value() != round(item.arrow_head_size * 100):
                    self._marker_head_size.setValue(round(item.arrow_head_size * 100))
                self._set_combo(self._marker_route, item.arrow_route.value)
                if self._marker_bend.value() != round(item.arrow_curve_bend * 100):
                    self._marker_bend.setValue(round(item.arrow_curve_bend * 100))
                self._marker_vertical_first.setChecked(item.arrow_elbow_vertical_first)
                self._set_combo(self._marker_shape, "z" if item.arrow_elbow_z else "l")
                if self._marker_split.value() != round(item.arrow_elbow_split * 100):
                    self._marker_split.setValue(round(item.arrow_elbow_split * 100))
                self._marker_shadow.setChecked(item.arrow_shadow)
                if self._marker_shadow_strength.value() != round(item.arrow_shadow_strength * 100):
                    self._marker_shadow_strength.setValue(round(item.arrow_shadow_strength * 100))
                for row in self._marker_arrow_rows:
                    self._marker_form.setRowVisible(row, has_arrow)
                curve = has_arrow and item.arrow_route is ConnectorRoute.CURVE
                elbow = has_arrow and item.arrow_route is ConnectorRoute.ELBOW
                self._marker_form.setRowVisible(self._marker_bend_row, curve)
                self._marker_form.setRowVisible(self._marker_shape_row, elbow)
                self._marker_form.setRowVisible(self._marker_split_row, elbow and item.arrow_elbow_z)
                self._marker_form.setRowVisible(self._marker_vertical_first, elbow)
                self._marker_form.setRowVisible(self._marker_shadow, has_arrow)
                self._marker_form.setRowVisible(self._marker_shadow_row, has_arrow and item.arrow_shadow)
                self._marker_stroke.set_value(item.stroke_color or pal.marker, item.stroke_color is not None)
                self._marker_arrow_color.set_value(item.arrow_color or pal.arrow, item.arrow_color is not None)
                self._marker_glow_color.set_value(item.glow_color or pal.glow, item.glow_color is not None)
                self._sync_glow_rows(self._marker_form, self._marker_glow_spins, self._marker_glow_rows, item, item.glow)
            elif isinstance(item, Arrow):
                self._pages.setCurrentIndex(_PAGE_ARROW)
                self._title.setText(
                    "Linea" if item.head_start is HeadStyle.NONE and item.head_end is HeadStyle.NONE else "Flecha"
                )
                self._set_combo(self._arrow_head_start, item.head_start.value)
                self._set_combo(self._arrow_head_end, item.head_end.value)
                self._set_combo(self._arrow_style, item.line_style.value)
                self._arrow_style.setEnabled(item.body is ArrowBody.UNIFORM)   # un cuerpo conico no lleva rayas
                self._set_combo(self._arrow_body, item.body.value)
                self._set_combo(self._arrow_route, item.route.value)
                if self._arrow_head_size.value() != round(item.head_size * 100):
                    self._arrow_head_size.setValue(round(item.head_size * 100))
                if self._arrow_bend.value() != round(item.curve_bend * 100):
                    self._arrow_bend.setValue(round(item.curve_bend * 100))
                self._arrow_form.setRowVisible(self._arrow_bend_row, item.route is ConnectorRoute.CURVE)
                self._arrow_shadow.setChecked(item.shadow)
                if self._arrow_shadow_strength.value() != round(item.shadow_strength * 100):
                    self._arrow_shadow_strength.setValue(round(item.shadow_strength * 100))
                self._arrow_form.setRowVisible(self._arrow_shadow_row, item.shadow)
                self._arrow_vertical_first.setChecked(item.elbow_vertical_first)
                elbow = item.route is ConnectorRoute.ELBOW
                self._set_combo(self._arrow_shape, "z" if item.elbow_z else "l")
                if self._arrow_split.value() != round(item.elbow_split * 100):
                    self._arrow_split.setValue(round(item.elbow_split * 100))
                self._arrow_form.setRowVisible(self._arrow_vertical_first, elbow)
                self._arrow_form.setRowVisible(self._arrow_shape_row, elbow)
                self._arrow_form.setRowVisible(self._arrow_split_row, elbow and item.elbow_z)
                if abs(self._arrow_width.value() - item.width) > 1e-9:
                    self._arrow_width.setValue(item.width)
                self._arrow_glow.setChecked(item.glow)
                self._arrow_color.set_value(item.color or pal.arrow, item.color is not None)
                self._arrow_glow_color.set_value(item.glow_color or pal.glow, item.glow_color is not None)
                self._sync_glow_rows(self._arrow_form, self._arrow_glow_spins, self._arrow_glow_rows, item, item.glow)
            elif isinstance(item, StepBadge):
                self._pages.setCurrentIndex(_PAGE_STEP)
                self._title.setText("Paso numerado")
                if self._step_number.value() != item.number:
                    self._step_number.setValue(item.number)
                self._step_form.setRowVisible(self._step_number, not group)   # el numero es de cada paso
                self._step_color.set_value(item.color or pal.step, item.color is not None)
                self._set_combo(self._step_numbering, item.numbering.value)
                self._set_combo(self._step_shape, item.shape.value)
                self._step_fill.set_value(item.fill_color or CARD_FILL, item.fill_color is not None)
                self._step_number_color.set_value(
                    item.number_color or item.color or pal.step, item.number_color is not None
                )
                if abs(self._step_size.value() - item.size) > 1e-9:
                    self._step_size.setValue(item.size)
                number_size = item.number_size or 0.0
                if abs(self._step_number_size.value() - number_size) > 1e-9:
                    self._step_number_size.setValue(number_size)
                if abs(self._step_stroke.value() - item.border_width) > 1e-9:
                    self._step_stroke.setValue(item.border_width)
                self._step_glow.setChecked(item.glow)
                self._step_glow_color.set_value(item.glow_color or pal.glow, item.glow_color is not None)
                self._step_form.setRowVisible(self._step_glow_color, item.glow)
                self._sync_glow_rows(self._step_form, self._step_glow_spins, self._step_glow_rows, item, item.glow)
            elif isinstance(item, Icon):
                self._pages.setCurrentIndex(_PAGE_ICON)
                self._title.setText("Icono")
                self._set_combo(self._icon_kind, item.kind.value)
                self._set_combo(self._icon_style, item.style.value)
                base = item.color or ICON_COLORS[item.kind.value]
                self._icon_color.set_value(base, item.color is not None)
                light_glyph = item.style is IconStyle.SEAL and item.kind is not IconKind.STAR
                self._icon_glyph_color.set_value(item.glyph_color or (ICON_LIGHT if light_glyph else base),
                                                 item.glyph_color is not None)
                self._icon_form.setRowVisible(self._icon_glyph_color, item.kind is not IconKind.STAR)   # la estrella no lleva simbolo
                self._set_spin(self._icon_size, item.size)
                self._icon_ring.setChecked(item.ring)
                self._icon_glow.setChecked(item.glow)
                self._icon_glow_color.set_value(item.glow_color or pal.glow, item.glow_color is not None)
                self._icon_form.setRowVisible(self._icon_glow_color, item.glow)
                self._sync_glow_rows(self._icon_form, self._icon_glow_spins, self._icon_glow_rows, item, item.glow)
            elif isinstance(item, Emoji):
                self._pages.setCurrentIndex(_PAGE_EMOJI)
                self._title.setText("Emoji")
                self._emoji_button.setText(item.char)
                self._set_spin(self._emoji_size, item.size)
                self._emoji_flip.setChecked(item.flip)
                self._emoji_shadow.setChecked(item.shadow)
                if self._emoji_shadow_strength.value() != round(item.shadow_strength * 100):
                    self._emoji_shadow_strength.setValue(round(item.shadow_strength * 100))
                self._emoji_form.setRowVisible(self._emoji_shadow_row, item.shadow)
            elif isinstance(item, TextLabel):
                self._pages.setCurrentIndex(_PAGE_TEXT)
                self._title.setText("Etiqueta de texto")
                if self._text_edit.toPlainText() != item.text:
                    self._text_edit.setPlainText(item.text)
                self._text_form.setRowVisible(self._text_edit, not group)   # el texto es de cada etiqueta
                if self._text_size.value() != round(item.size):
                    self._text_size.setValue(round(item.size))
                self._text_bold.setChecked(item.bold)
                self._set_combo(self._text_align, item.align.value)
                self._text_color.set_value(item.color, item.color.upper() != CREAM.upper())
                if self._text_opacity.value() != round(item.opacity * 100):
                    self._text_opacity.setValue(round(item.opacity * 100))
            elif isinstance(item, Magnifier):
                self._pages.setCurrentIndex(_PAGE_LENS)
                self._title.setText("Lupa")
                if abs(self._lens_zoom.value() - item.zoom) > 1e-9:
                    self._lens_zoom.setValue(item.zoom)
                self._lens_warning.setVisible(item.zoom > RECOMMENDED_MAX_ZOOM)
                self._set_combo(self._lens_shape, item.shape.value)
                if self._lens_corner.value() != round(item.corner * 100):
                    self._lens_corner.setValue(round(item.corner * 100))
                self._lens_form.setRowVisible(self._lens_corner_row, item.shape is LensShape.ROUNDED)
                self._lens_connector.setChecked(item.connector)
                self._lens_frame.set_value(item.frame_color or pal.lens, item.frame_color is not None)
                if abs(self._lens_frame_width.value() - item.frame_width) > 1e-9:
                    self._lens_frame_width.setValue(item.frame_width)
                self._set_combo(self._lens_frame_style, item.frame_style.value)
                inherited = item.frame_color or pal.lens   # origen y conector sin color propio siguen al marco
                self._lens_source_color.set_value(item.source_color or inherited, item.source_color is not None)
                self._set_spin(self._lens_source_width, item.source_width or 0.0)
                self._set_combo(self._lens_source_style, item.source_style.value)
                self._lens_connector_color.set_value(
                    item.connector_color or inherited, item.connector_color not in (None, RED))
                self._set_spin(self._lens_connector_width, item.connector_width or 0.0)
                self._set_combo(self._lens_connector_style, item.connector_style.value)
                for row in (self._lens_connector_header, self._lens_connector_color,
                            self._lens_connector_width_row, self._lens_connector_style_row,
                            self._lens_connector_route_row):
                    self._lens_form.setRowVisible(row, item.connector)
                self._set_combo(self._lens_connector_route, item.connector_route.value)
                self._lens_form.setRowVisible(
                    self._lens_connector_reset, item.connector and item.custom_connector and not group)
                self._lens_form.setRowVisible(self._lens_replace_btn, not group)
                self._lens_glow.setChecked(item.glow)
                self._lens_glow_color.set_value(item.glow_color or pal.glow, item.glow_color is not None)
                self._lens_connector_glow.setChecked(item.connector_glow)
                self._lens_form.setRowVisible(self._lens_connector_glow, item.connector)
                # el color del resplandor es uno solo: se ve si alguno de los dos resplandores esta activo
                self._lens_form.setRowVisible(
                    self._lens_glow_color, item.glow or (item.connector and item.connector_glow)
                )
                self._sync_glow_rows(self._lens_form, self._lens_glow_spins, self._lens_glow_rows, item,
                                     item.glow or (item.connector and item.connector_glow))
            elif isinstance(item, Stroke):
                self._pages.setCurrentIndex(_PAGE_STROKE)
                self._title.setText("Lapiz" if item.mode is PenMode.PEN else "Resaltador libre")
                self._set_combo(self._pen_mode, item.mode.value)
                default_color = pal.pen if item.mode is PenMode.PEN else pal.highlight
                self._pen_color.set_value(item.color or default_color, item.color is not None)
                self._set_spin(self._pen_width, item.width)
                if self._pen_opacity.value() != round(item.opacity * 100):
                    self._pen_opacity.setValue(round(item.opacity * 100))
                self._pen_glow.setChecked(item.glow)
                self._pen_glow_color.set_value(item.glow_color or pal.glow, item.glow_color is not None)
                self._pen_form.setRowVisible(self._pen_glow_color, item.glow)
                self._sync_glow_rows(self._pen_form, self._pen_glow_spins, self._pen_glow_rows, item, item.glow)
            elif isinstance(item, Highlight):
                self._pages.setCurrentIndex(_PAGE_HIGHLIGHT)
                self._title.setText("Resaltador")
                effective = item.color or pal.highlight
                self._hl_color.set_value(effective, item.color is not None)
                self._hl_swatches.set_current(effective)
                self._set_combo(self._hl_mode, item.mode.value)
                if self._hl_opacity.value() != round(item.opacity * 100):
                    self._hl_opacity.setValue(round(item.opacity * 100))
                if abs(self._hl_radius.value() - item.radius) > 1e-9:
                    self._hl_radius.setValue(item.radius)
            elif isinstance(item, Bracket):
                self._pages.setCurrentIndex(_PAGE_BRACKET)
                self._title.setText(BRACKET_TITLES[item.kind])
                self._set_combo(self._br_kind, item.kind.value)
                self._set_spin(self._br_depth, item.depth)
                self._br_flip.setChecked(item.flip)
                self._set_spin(self._br_width, item.width)
                self._br_color.set_value(item.color or pal.arrow, item.color is not None)
                self._br_glow.setChecked(item.glow)
                self._br_glow_color.set_value(item.glow_color or pal.glow, item.glow_color is not None)
                self._sync_glow_rows(self._br_form, self._br_glow_spins, self._br_glow_rows, item, item.glow)
                self._set_combo(self._br_tip, item.tip.value)
                if self._br_label.currentText() != item.label:
                    self._br_label.setEditText(item.label)
                self._set_combo(self._br_preset, item.label_preset)
                if self._br_label_size.value() != round(item.label_size):
                    self._br_label_size.setValue(round(item.label_size))
                if self._br_label_opacity.value() != round(item.label_opacity * 100):
                    self._br_label_opacity.setValue(round(item.label_opacity * 100))
                self._set_combo(self._br_icon, item.tip_icon.value)
                if self._br_icon_size.value() != round(item.tip_icon_size):
                    self._br_icon_size.setValue(round(item.tip_icon_size))
                is_text, is_icon = item.tip is TipContent.TEXT, item.tip is TipContent.ICON
                for row in (self._br_label_row, self._br_preset_row, self._br_label_size_row, self._br_label_opacity_row):
                    self._br_form.setRowVisible(row, is_text)
                for row in (self._br_icon_row, self._br_icon_size_row):
                    self._br_form.setRowVisible(row, is_icon)
            elif isinstance(item, ImageOverlay):
                self._pages.setCurrentIndex(_PAGE_IMAGE)
                self._title.setText("Imagen pegada")
                pct = overlay_geometry.scale_percent(item)
                text = (f"{round(item.rect.w)} x {round(item.rect.h)} px: {pct:.0f} % de su tamano real "
                        f"({item.size[0]} x {item.size[1]})")
                self._img_info.setText(text + (". Ampliada: se ve suavizada." if pct > 100.5 else "."))
                self._img_real.setEnabled(not group and not overlay_geometry.is_real_size(item))
                self._img_front.setEnabled(self._c.can_reorder(Order.FRONT))
                self._img_back.setEnabled(self._c.can_reorder(Order.BACK))
                if self._img_opacity.value() != round(item.opacity * 100):
                    self._img_opacity.setValue(round(item.opacity * 100))
                self._set_spin(self._img_corner, item.corner)
                self._img_border.setChecked(item.border)
                self._img_shadow.setChecked(item.shadow)
                if self._img_shadow_strength.value() != round(item.shadow_strength * 100):
                    self._img_shadow_strength.setValue(round(item.shadow_strength * 100))
                self._img_form.setRowVisible(self._img_strength_row, item.shadow)
            elif isinstance(item, Spotlight):
                self._pages.setCurrentIndex(_PAGE_FOCUS)
                self._title.setText("Foco")
                if self._focus_dim.value() != round(item.dim * 100):
                    self._focus_dim.setValue(round(item.dim * 100))
                self._set_spin(self._focus_blur, item.blur)
                self._set_spin(self._focus_corner, item.corner)
            elif isinstance(item, Redaction):
                self._pages.setCurrentIndex(_PAGE_REDACTION)
                self._title.setText("Pixelado")
                if self._redaction_block.value() != item.block:
                    self._redaction_block.setValue(item.block)
            else:
                self._pages.setCurrentIndex(_PAGE_EMPTY)
                self._title.setText("Propiedades")
            if group:
                self._title.setText(f"{self._title.text()} ({len(self._c.selected_ids)} seleccionados)")
            self._sync_document()
            self._refresh_resets()
            self._sync_align_strip()
            self._fit_page_size()
        finally:
            self._syncing = False

    def _sync_document(self) -> None:
        doc = self._c.doc
        self._doc_group.setVisible(doc is not None)
        self._colors_group.setVisible(doc is not None)
        if doc is None:
            return
        for key, picker in self._palette_pickers.items():
            picker.set_hex_color(getattr(doc.palette, key))
        self._restore_btn.setEnabled(doc.palette != brand_palette())
        if self._padding_spin.value() != doc.padding:
            self._padding_spin.setValue(doc.padding)
        auto = doc.style_scale is None
        self._scale_auto.setChecked(auto)
        self._scale_spin.setEnabled(not auto)
        shown = round(doc_scale(doc), 2)
        if abs(self._scale_spin.value() - shown) > 1e-9:
            self._scale_spin.setValue(shown)
        # el aviso del recorte solo se calcula con la pagina visible (no durante los arrastres)
        needed = required_padding(doc) if self._pages.currentIndex() == _PAGE_EMPTY else 0
        self._sync_crop(doc)
        clipped = needed > doc.padding
        self._clip_notice.setVisible(clipped)
        self._clip_btn.setVisible(clipped)
        if clipped:
            self._clip_notice.setText("El resplandor o alguna etiqueta se recorta en el borde de la captura.")
            self._clip_btn.setText(f"Agregar margen de {needed} px")

    def _sync_crop(self, doc) -> None:
        """Datos del recorte: en la pagina del documento y en la de la herramienta Recortar."""
        crop = doc.crop
        on_page = self._pages.currentIndex() in (_PAGE_EMPTY, _PAGE_CROP)
        outside = items_outside_view(doc) if crop is not None and on_page else []
        warning = f"{len(outside)} anotacion(es) quedan fuera del recorte y no se exportan." if outside else ""
        view = doc.view
        info = f"Recorte: {int(view.w)} x {int(view.h)} px"
        self._crop_info.setText(f"{info}\n{warning}" if warning else info)
        self._crop_info.setVisible(crop is not None and self._pages.currentIndex() == _PAGE_EMPTY)
        self._crop_remove.setVisible(crop is not None)
        self._crop_remove_tool.setEnabled(crop is not None)
        self._crop_outside.setText(warning)
        self._crop_outside.setVisible(bool(warning))
        self._update_crop_size()

    def _update_crop_size(self) -> None:
        """Tamano del recuadro de recorte, en vivo mientras se arrastra."""
        doc = self._c.doc
        rect = self._c.crop_rect()
        if doc is None or rect is None:
            return
        shown = rect if self._c.crop_draft is not None or doc.crop is not None else None
        self._crop_size.setText(
            f"{int(rect.w)} x {int(rect.h)} px" if shown else "Sin recorte (imagen completa)"
        )

    @staticmethod
    def _set_spin(spin: QDoubleSpinBox, value: float) -> None:
        if abs(spin.value() - value) > 1e-9:
            spin.setValue(value)

    @staticmethod
    def _set_combo(combo: QComboBox, data: str) -> None:
        index = combo.findData(data)
        if index >= 0 and combo.currentIndex() != index:
            combo.setCurrentIndex(index)
