# Arquitectura — pestaña "Anotar"

Editor de capturas dentro de Cover Studio: marcador con resplandor, flechas,
pasos numerados, pixelado para anonimizar y lupa. Mantiene la identidad visual
de `excel-solutions-social` (`infographic_builder.py`).

Estado: **las 6 fases hechas.**

Fase 6, pulido:
- Margen extra alrededor de la captura (`AnnotationDoc.padding`) y escala de trazo
  manual o automatica, ambos con deshacer (`_DocPropertyCommand`, que fusiona los
  cambios seguidos de la misma propiedad).
- `core/annotate/bounds.py`: `required_padding(doc)` calcula, a partir de lo realmente
  dibujado (resplandor, flechas, etiquetas), cuantos px de margen evitan el recorte.
  El panel avisa y ofrece "Agregar margen de N px"; al exportar tambien avisa.
- El lienzo recorta lo que se sale del area exportada (imagen + margen): la pantalla
  muestra lo mismo que saldra en el PNG.
- Guardar proyecto (CTRL + S), abrir `.anotar.json` desde "Abrir...", Copiar al
  portapapeles (CTRL + C, `render_bytes`).
- Estado "sin guardar" = `not QUndoStack.isClean()`: volver con deshacer al estado
  guardado lo deja limpio. Confirma antes de abrir otra captura o cerrar la ventana;
  la pestaña muestra un asterisco.
- 283 pruebas en total. `tests/conftest.py` descarta por defecto el dialogo de cambios
  sin guardar (es modal: sin esto una prueba se queda esperando para siempre).

Fase 5, la lupa (resumen original):

Fase 5, la lupa (`Magnifier`):
- `core/annotate/lens.py` (puro): origen efectivo (circular = cuadrado de lado max(w,h)),
  lente = origen x zoom, conector (dos tangentes externas si es circular; una recta
  entre bordes si es rectangular), colocación automática (`default_lens_center`) y
  `is_crowded`.
- El recorte sale del bitmap YA pixelado (`raster.lens_crops`): un dato anonimizado
  no reaparece dentro de una lupa ni en el SVG. En pantalla el recorte se cachea por
  (pixelados, origen, zoom, forma); mover el lente no lo recalcula.
- Edición: el lente y el origen se mueven por separado (cuerpo del lente vs borde del
  origen), un asa en la esquina del lente cambia el zoom, y las 8 asas del origen lo
  redimensionan. Cambiar zoom o forma recoloca el lente si queda encima o a menos de
  la mitad del hueco estándar de su origen. Botón "Recolocar lupa" en el panel.
- Zoom recomendado hasta 3x; arriba de eso el panel avisa que el texto se verá borroso.
- 242 pruebas en total.

Fase 4: edición interactiva.
- `core/annotate/edit.py` (puro): hit-testing, asas, mover y redimensionar.
- `ui/annotate/controller.py`: herramienta, selección, gestos y pila de deshacer/rehacer
  (`QUndoStack`). Los gestos modifican el documento en vivo y al soltar empujan UN
  comando idempotente; los cambios seguidos de propiedades y los empujones con
  flechas se fusionan en un solo paso.
- `ui/annotate/panel.py`: propiedades por tipo. `ui/annotate/canvas.py`: mouse,
  teclado (Suprimir, Esc, flechas, MAYÚS para 10 px), caja y asas de selección.
- Herramientas: Seleccionar, Marcador, Flecha, Paso, Texto, Pixelar. Cada una
  vuelve a Seleccionar tras dibujar. Un clic o arrastre minúsculo no crea nada.
- 163 + 16 pruebas de interacción con eventos de mouse y teclado reales.

(Lo de abajo describe las fases 1-3, ya implementadas.)
- `core/annotate/` (style, model, primitives, text_measure, errors, raster, svg, io).
- `ui/annotate/` (painter, canvas, tab) + `ui/dialogs.py`; `main_window.py` ahora
  es un `QTabWidget` "Portada" | "Anotar". La pestaña abre, pega (`CTRL + V`) y
  recibe arrastres; muestra la captura con sus anotaciones; exporta PNG/SVG con la
  guarda de sobrescritura. Aún no se puede crear anotaciones con el mouse.
- 69 tests de anotaciones. Los de UI corren con `QT_QPA_PLATFORM=offscreen`, que en
  Windows no tiene fuentes: el texto sale como cuadros en `grab()`. Para revisar a
  ojo, renderizar con la plataforma `windows` (la ventana no necesita verse).

Pendiente: herramientas interactivas (fase 4), lupa (`Magnifier`, fase 5), pulido (fase 6).

Decisión de la fase 3: al exportar SOBRE la captura original, se respalda como
`<nombre>.original.<ext>` y la pestaña sigue editando contra el respaldo (así el
proyecto `.anotar.json` nunca apunta a un archivo ya anotado).

Nota: en el código, `Magnifier` todavía no existe en el modelo; entra en la fase 5.
La firma `Annotation` hoy es `Marker | Arrow | StepBadge | TextLabel | Redaction`.

---

## 1. Decisiones

| Decisión | Por qué |
|---|---|
| Pestaña dentro de Cover Studio, no otra app | Reusa PySide6, resvg, drag&drop, guarda de sobrescritura y presets. |
| Captura de pantalla fuera de alcance | Lightshot / `Win + Shift + S` ya lo hacen. La pestaña acepta `CTRL + V`, arrastrar y Examinar. |
| **Una sola geometría, dos rasterizadores** | `core` produce una lista de primitivas (rect, línea, polígono, círculo, imagen recortada). La UI las pinta con `QPainter` para editar a 60 fps; el export las convierte a SVG y las rasteriza con resvg. La geometría nunca se duplica; solo puede variar el antialiasing. |
| No se renderiza con resvg mientras se edita | Medido en este proyecto: 180–640 ms por render a 1080p. Inservible para arrastrar. |
| Coordenadas siempre en píxeles de la imagen fuente | Mismo patrón que `PreviewWidget._widget_to_canvas`. Evita la clase de bugs de escala. |
| Pixelado antes que todo lo demás | Se aplica al bitmap base con Pillow. La lupa y el export SVG usan ese bitmap ya pixelado, así que **un dato anonimizado nunca reaparece dentro de una lupa ni en el SVG**. |
| **Etiqueta de texto (`TextLabel`)**, más potente que la de Lightshot | Multilínea, negrita, alineación, fondo con opacidad, borde, esquinas redondeadas, contorno para texto suelto, y 4 presets de marca (`nota`, `exito`, `alerta`, `libre`). Tradeoff conocido: el texto queda quemado en el PNG, así que `check_collisions.py` no lo ve y no es accesible. Por eso se recomienda dejar el texto largo para la infografía y usar la etiqueta para rótulos cortos. |
| Proyecto re-editable | Las anotaciones se guardan como JSON junto a la captura (`captura.anotar.json`). Si encuentras un error después de exportar, reabres y corriges, no redibujas. |

---

## 2. Identidad visual (valores copiados de `infographic_builder.py`)

Se copian como constantes en `core/annotate/style.py` con un comentario que
cite la fuente. No se importa el builder: vive en AppData y su ruta cambia.

| Elemento | Valor |
|---|---|
| Resplandor | `#E8B95C`, anillos `GLOW = ((i*2.2, round(0.55*(1-i/10)**1.6, 4)) for i in 1..9)`, `stroke-width 4.5`, `rx = rx + off` |
| Recuadro | `#621132`, `sw = 5`, `rx = 6` |
| Flecha | largo 72, separación 6 del recuadro, punta `head = 13` (1.3 × 0.8), glow de la flecha `sw + 8` a opacidad 0.30 |
| Paso numerado | círculo r=20, borde `#B38E5D` sw 2.5, número `#B38E5D` bold 17 |
| Marco de lupa | `#D4C19C` (tan = marcos, según la paleta) |

**Ajuste necesario para capturas** (no existe en el builder porque ahí el
círculo va sobre fondo navy): el paso numerado lleva relleno `#1B3350` (card
fill). Un círculo solo con borde dorado se pierde sobre una captura clara.

**Escala de marca.** El builder dibuja sobre un lienzo de ~1600 px. Una captura
de 4K con un trazo de 5 px se ve fino una vez reducida en la infografía. Todos
los grosores, radios y largos se multiplican por
`style_scale = image_width / 1600` (automático, editable con un slider).

---

## 3. Lupa

Amplía una región y la muestra en un lente aparte, unido a la región de origen.

```
modelo:  source (rect en px de imagen) · lens_center · lens_size · zoom · shape (circle|rounded) · connector (bool)
render:  Pillow recorta `source` del bitmap YA pixelado, lo amplía con LANCZOS al tamaño del lente
         y ese recorte se incrusta como imagen propia, recortada con clipPath.
marco:   tan #D4C19C, 4 px × style_scale; contorno discontinuo tan sobre la región de origen;
         conector: dos líneas tangentes (círculo) o una línea recta entre bordes (rounded).
```

Reglas:
- **Zoom recomendado 1.5x–2.5x.** Arriba de ~2.5x el texto de un bitmap se ve borroso; ningún algoritmo inventa detalle. La UI avisa arriba de 3x.
- El lente nunca tapa su propia región de origen; se coloca automáticamente en el lado con más espacio y luego se arrastra.
- Para texto que realmente necesita ser legible en un teléfono, lo correcto sigue siendo capturar con más zoom en Excel. La lupa es para señalar un detalle dentro de una captura amplia, no para rescatar una captura mala. Esto va en el tooltip.

Se amplía con Pillow y no con un `transform scale` dentro del SVG porque así
se controla el filtro (LANCZOS) y el resultado es igual en el editor y en el
export.

---

## 4. Archivos

```
core/annotate/
  __init__.py
  style.py        constantes de marca + style_scale
  model.py        dataclasses del documento de anotaciones
  primitives.py   modelo -> lista de primitivas (aquí vive el port de marker())
  raster.py       Pillow: carga, pixelado, recorte de lupa
  svg.py          primitivas -> SVG; reusa render_png_bytes de core/geometry.py
  io.py           guardar/cargar el JSON sidecar (mismo patrón que presets.py)

ui/annotate/
  __init__.py
  tab.py          AnnotateTab: barra de herramientas + lienzo + panel de propiedades
  canvas.py       QGraphicsView/QGraphicsScene, selección y manijas
  painter.py      pinta primitivas con QPainter
  commands.py     QUndoCommand para crear/mover/redimensionar/borrar

ui/main_window.py  el widget central pasa a QTabWidget: "Portada" | "Anotar"

tests/
  test_annotate_primitives.py  test_annotate_raster.py
  test_annotate_svg.py         test_annotate_io.py
```

---

## 5. Firmas principales

```python
# core/annotate/model.py
class ArrowSide(str, Enum):  AUTO="auto"; LEFT="left"; RIGHT="right"; TOP="top"; BOTTOM="bottom"; NONE="none"
class LensShape(str, Enum):  CIRCLE="circle"; ROUNDED="rounded"

@dataclass(frozen=True)
class Rect:  x: float; y: float; w: float; h: float

@dataclass(frozen=True)
class Marker:     id: str; rect: Rect; arrow: ArrowSide = ArrowSide.AUTO; glow: bool = True
@dataclass(frozen=True)
class Arrow:      id: str; start: tuple[float, float]; end: tuple[float, float]; glow: bool = True
@dataclass(frozen=True)
class StepBadge:  id: str; center: tuple[float, float]; number: int
@dataclass(frozen=True)
class Redaction:  id: str; rect: Rect; block: int = 12
@dataclass(frozen=True)
class Magnifier:  id: str; source: Rect; lens_center: tuple[float, float]; lens_size: float
                  zoom: float = 2.0; shape: LensShape = LensShape.CIRCLE; connector: bool = True

Annotation = Marker | Arrow | StepBadge | Redaction | Magnifier

@dataclass
class AnnotationDoc:
    image_path: Path
    image_size: tuple[int, int]
    items: list[Annotation]            # orden de dibujo; las Redaction se aplican primero siempre
    style_scale: float | None = None   # None = automático (ancho / 1600)
    padding: int = 0                   # margen extra relleno #1B3350 para que el glow no se corte

# core/annotate/primitives.py
@dataclass(frozen=True)
class PRect:    rect: Rect; stroke: str; width: float; opacity: float; rx: float; fill: str | None = None
@dataclass(frozen=True)
class PLine:    a: tuple[float, float]; b: tuple[float, float]; stroke: str; width: float; opacity: float; dash: str | None = None
@dataclass(frozen=True)
class PPolygon: points: tuple[tuple[float, float], ...]; fill: str | None; stroke: str | None; width: float; opacity: float
@dataclass(frozen=True)
class PCircle:  center: tuple[float, float]; r: float; fill: str | None; stroke: str; width: float
@dataclass(frozen=True)
class PText:    pos: tuple[float, float]; text: str; size: float; color: str; bold: bool
@dataclass(frozen=True)
class PImage:   key: str; dest: Rect; clip: LensShape     # key -> imagen recortada por raster.py

Primitive = PRect | PLine | PPolygon | PCircle | PText | PImage

def resolve_arrow_side(marker: Marker, image_size, others: Sequence[Annotation], scale: float) -> ArrowSide:
    """AUTO -> el lado con más espacio libre dentro de la imagen y sin pasar sobre otras anotaciones."""
def marker_primitives(m: Marker, scale: float, side: ArrowSide) -> list[Primitive]:
    """Port 1:1 de Doc.marker(): anillos de glow, recuadro, línea + punta con su glow."""
def arrow_primitives(a: Arrow, scale: float) -> list[Primitive]: ...
def step_primitives(s: StepBadge, scale: float) -> list[Primitive]: ...
def magnifier_primitives(g: Magnifier, scale: float) -> list[Primitive]: ...
def build_primitives(doc: AnnotationDoc) -> list[Primitive]:
    """Las Redaction no producen primitivas: viven en el bitmap."""

# core/annotate/raster.py
def load_image(path: Path) -> Image.Image:                 # exif_transpose + RGBA
def apply_redactions(img: Image.Image, items: Sequence[Annotation]) -> Image.Image:
    """Pixelado irreversible: reduce el bloque con BOX y lo regresa con NEAREST."""
def lens_crops(img: Image.Image, items: Sequence[Annotation]) -> dict[str, Image.Image]:
    """Un recorte LANCZOS por lupa, tomado del bitmap ya pixelado."""

# core/annotate/svg.py
def to_svg(doc: AnnotationDoc, base: Image.Image, crops: dict[str, Image.Image],
           primitives: Sequence[Primitive]) -> str: ...
def export_png(doc: AnnotationDoc, output_path: Path) -> None:
    """load -> apply_redactions -> lens_crops -> build_primitives -> to_svg -> render_png_bytes."""

# core/annotate/io.py
def sidecar_path(image_path: Path) -> Path:                # captura.png -> captura.anotar.json
def save_doc(doc: AnnotationDoc, path: Path) -> None: ...
def load_doc(path: Path) -> AnnotationDoc: ...
```

---

## 6. Tests que no son opcionales

- **Port fiel de `marker()`:** para `marker(100, 100, 200, 50, arrow="left")` con `scale=1`, las coordenadas de la línea y de la punta coinciden con las que produce el builder (valores calculados a mano y fijados en el test).
- **El dato pixelado no se filtra:** después de `export_png` con una `Redaction`, el SVG intermedio no contiene el base64 del archivo original, y los píxeles dentro de una lupa que cubre la zona pixelada salen pixelados.
- Pixelado: dentro de cada bloque todos los píxeles son iguales.
- Lupa: el recorte mide `lens_size` y el lente no se superpone a su `source`.
- `resolve_arrow_side`: un marcador pegado al borde izquierdo nunca recibe flecha izquierda.
- Ida y vuelta del JSON sidecar.

---

## 7. Exportar

- Salida por defecto: `<nombre>-anotada.png` junto a la captura. **El original nunca se sobrescribe por defecto**; si el usuario elige la misma ruta, se reusa el diálogo `SOBRESCRIBIR` de la pestaña Portada.
- Opcional: SVG (con el bitmap ya pixelado incrustado) y copiar al portapapeles.
- Aviso si un marcador queda a menos de 20 px × `style_scale` del borde: el glow se recorta. Ofrecer `padding`.

---

## 8. Fases (cada una cabe en una sesión corta)

1. `style.py`, `model.py`, `primitives.py` (marcador, flecha, paso) + tests. Sin UI.
2. `raster.py`, `svg.py`, `io.py` + tests. Al terminar ya se puede anotar desde un JSON sin abrir ventana.
3. Pestaña: `QTabWidget`, cargar/pegar/arrastrar, mostrar la captura con sus anotaciones, botón Exportar.
4. Herramientas interactivas: crear, seleccionar, mover, redimensionar, borrar, deshacer.
5. Lupa interactiva + colocación automática del lente.
6. Pulido: reabrir desde el sidecar, copiar al portapapeles, padding.

## Para después (fuera de este alcance)

Exportar las anotaciones como datos para que `infographic_builder.py` dibuje los
marcadores como vectores en la infografía, en vez de quemados en el PNG. Así
`check_collisions.py` también los podría verificar.

---

## Cambios posteriores

### Colores (paleta del documento + color propio por anotacion)

- `core/annotate/palette.py` (sin Qt): `Palette(marker, arrow, glow, lens, step)` con los
  colores de marca por defecto; `palette_to_dict` / `palette_from_dict` (un dato invalido o
  ausente cae al de marca SOLO en ese campo, asi un proyecto viejo se abre igual).
- Cada anotacion tiene campos de color opcionales (`Marker.stroke_color/glow_color/arrow_color`,
  `Arrow.color/glow_color`, `StepBadge.color`, `Magnifier.frame_color`); `None` = usa la paleta.
  Las primitivas reciben la paleta (`palette=BRAND_PALETTE` por defecto, asi nada existente cambio).
- El contorno navy que da contraste a los trazos de la lupa NO es configurable a proposito.
- Pendiente a futuro: guardar la paleta como preset (el modulo ya esta aparte, sin Qt, para eso),
  y selectores de color para las etiquetas de texto (hoy solo por presets).

### Granularidad del deshacer

Una decision es un paso. Los colores se eligen en un dialogo modal: cada uno es su propio paso
(`edit_selected(_merge=False, ...)`, `set_palette` sin fusion). Las ediciones de propiedades solo se
fusionan si son del MISMO campo (`_ReplaceCommand` guarda los campos editados): escribir texto o girar
un spinbox es un paso; cambiar forma y luego zoom son dos. `_merge` lleva guion bajo para no chocar
con campos de los dataclasses (un parametro llamado `text` ya causo ese bug).

### Lupa: forma ovalada y esquinas ajustables

- `LensShape.ELLIPSE`: el origen y el lente son ovalos con las proporciones del rectangulo arrastrado
  (el circulo, en cambio, cuadra el origen). Pasar de circular a ovalada conserva lo arrastrado.
- `Magnifier.corner` (0 a 0.5, por defecto 0.12 = el de siempre): esquinas del lente rectangular.
- Primitiva nueva `PEllipse` (pintor, SVG, bounds). Conector ovalado: recta entre los bordes sobre
  la linea de los centros. La seleccion de un ovalo ignora la esquina vacia de su caja.
- Un ovalo recorta el texto en sus puntas: para texto conviene la forma rectangular.


### Recorte no destructivo

- `AnnotationDoc.crop: Rect | None` (pixeles de la fuente, enteros) y `doc.view` = el recorte o la imagen
  completa. Las anotaciones NO se mueven: siguen en coordenadas de la fuente. `core/annotate/crop.py` (sin Qt)
  tiene `normalize_crop` (limita a la imagen, redondea, descarta lo menor a 16 px o lo que cubre todo),
  asas y `resize_crop`.
- Export (`svg.py`): lienzo = `view` + margen, contenido trasladado por `-crop`. Al SVG solo viaja el bitmap
  recortado (los pixeles de fuera no quedan en el archivo). Pixelados y lupas leen el bitmap COMPLETO.
- `doc_scale` automatico usa el ancho de la IMAGEN completa, no el del recorte: recortar es una ventana y las
  anotaciones se ven igual (decidido con Svei tras ver que con el ancho del recorte se adelgazaban).
- Margen: `required_padding` mide contra `view`; lo que queda del todo fuera del recorte no pide margen y
  `bounds.items_outside_view` lo cuenta para avisar en el panel. Colocacion automatica de flecha y lupa usan
  `view` como region.
- Herramienta Recortar (`Tool.CROP`): el lienzo muestra la imagen COMPLETA con lo de fuera oscurecido y 8 asas
  (sin recorte, las asas estan en las esquinas de la imagen). El gesto vive en `controller.crop_draft` y al
  soltar empuja UN `_DocPropertyCommand("crop")`. Un arrastre menor a 16 px no hace nada. `Esc` cancela.
- El JSON guarda `"crop": [x, y, w, h] | null`; sin la clave o con un valor invalido abre la captura completa.

### Lupa: grosor del borde y resplandor

- `Magnifier.frame_width` (4 por defecto, 1 a 20, a escala 1): grosor del marco del lente. El contorno navy
  vale `frame_width + 4`; el origen punteado y el conector llevan la mitad (`frame_width / 2`, contorno `+2`).
  Con el valor por defecto el dibujo es identico al de siempre.
- `Magnifier.glow` (apagado por defecto) y `glow_color` (None = paleta): los mismos 9 anillos del marcador,
  alrededor del lente y siguiendo su forma (circulo, ovalo, rectangulo). Van DEBAJO de todo (conector y origen
  encima; la imagen del lente tapa lo que cae dentro). El origen punteado no lleva resplandor.

### Restablecer al valor por defecto (panel)

- `PropertiesPanel._reset_row` / `_field_row`: doble clic en la etiqueta de un control (como en DaVinci
  Resolve) o el boton de restablecer lo devuelven a su valor de fabrica. El boton solo se activa si el valor
  ya no es el de fabrica (`_refresh_resets` al final de `sync`). Restablecer es SU PROPIO paso de deshacer,
  asi que se puede volver al valor anterior.
- Cubre: margen, escala de trazo, lado de flecha, tamano y alineacion del texto, bloque del pixelado, zoom,
  forma, esquinas y grosor de la lupa, y el modo, intensidad y esquinas del resaltador. Las etiquetas de
  color (de anotacion o de la paleta del documento) tambien: doble clic = color de la paleta / de marca.
- El valor de fabrica puede depender del contexto (bloque del pixelado = 12 x escala; intensidad del
  resaltador segun su modo): `_field_row` acepta una funcion como `default`.
- Los checkboxes (resplandor, conector, negrita) no tienen restablecer.

### Resaltador

- `Highlight(id, rect, color=None, mode, opacity, radius)`; `Palette.highlight` es el color por defecto
  (amarillo). `style.HIGHLIGHT_SWATCHES`: amarillo #FFF200, verde #7CFC00, rosa #FF69B4, naranja #FFA500, azul
  claro #00BFFF (revisados sobre fondo claro y oscuro).
- Dos modos, medidos con resvg y con el pintor de Qt (dan lo mismo):
  - MARKER: `mix-blend-mode: multiply` (`PRect.blend`; en Qt, `CompositionMode_Multiply`). El color sale
    puro y el texto negro sigue negro. Sobre fondo OSCURO casi no se ve (multiplicar por casi negro).
  - OVERLAY: color translucido normal (intensidad 50 %). Se ve sobre oscuro; el texto pierde algo de contraste.
  Cambiar de modo ajusta la intensidad (100 % / 50 %) en un solo paso de deshacer.
- Se dibuja en el orden de la lista como cualquier anotacion (no es del bitmap): las lupas muestran la imagen
  SIN resaltar. No cuenta como obstaculo para las flechas ni la lupa (`item_bounds` = None).
- `ui/widgets.py::ColorSwatchRow`: fila de muestras reutilizable (aun solo la usa el resaltador).

### Seleccion: interior y flecha del marcador

- Bug reportado por Svei ("seleccionar no funciona"): un clic DENTRO de un marcador o sobre su flecha no
  seleccionaba nada (solo respondia el borde del recuadro). Ahora `edit.hit_test` acepta `arrows` (id de
  marcador -> (inicio, punta), calculado por `primitives.marker_arrow` / `controller.marker_arrows()`) y hace
  dos pasadas: primero lo que esta bajo el punto (borde, flecha, y todo lo demas); si no hay nada, el
  interior de un marcador. Asi lo que esta DENTRO de un marcador (un paso, un texto) sigue seleccionable.

### Zoom y desplazamiento del lienzo (solo de vista)

- `AnnotateCanvas` guarda `_zoom` (None = "Ajustar", tope 2x como siempre) y `_center`: el PUNTO DE LA IMAGEN
  que queda en el centro de la ventana (no un offset en pixeles). Asi un cambio de tamano de la ventana, de
  margen o de recorte (la herramienta Recortar muestra la imagen completa) no mueve lo que se mira.
  `view_layout()` sigue siendo el unico lugar que convierte pantalla <-> imagen; hit-test, asas, tolerancia y
  seleccion lo heredan sin cambios.
- Rueda = zoom hacia el cursor (el punto bajo el cursor no se mueve; x1.2 por clic, tope 32x, nunca baja del
  ajuste y a menos de 1 % del ajuste vuelve al modo ajustado). Boton central o Espacio + arrastrar = mover
  (el touchpad horizontal tambien). `_clamp_center`: si la imagen cabe se centra; si no, su borde nunca se
  separa mas de 12 px del borde de la ventana (no se puede "perder" la imagen ni dejar huecos grandes).
- Barra bajo el lienzo: Ajustar (CTRL + 0), 100 % (CTRL + 1), etiqueta de zoom; CTRL + / CTRL - acercan y
  alejan. Con escala > 2x se pintan los pixeles sin suavizar, para ubicar con precision.
- Cambiar de captura reinicia la vista a "Ajustar". El export no depende del zoom (hay un test con hash).

### Flecha del marcador movible

- `Marker.arrow_start` / `arrow_tip` (opcionales, van juntos; `Marker.custom_arrow`): la flecha puesta a mano, en
  pixeles de la imagen. None = la flecha automatica del lado de `arrow`. `primitives.marker_arrow` devuelve los
  puntos ya resueltos (propios o automaticos) y es lo que usan el dibujo, la seleccion y las asas.
- Un marcador con flecha suma dos asas, START (cola) y END (punta), a sus 8 del recuadro; gana la mas cercana al
  mouse. Arrastrar una fija AMBOS extremos (el otro se queda donde estaba). Arrastrar el cuerpo de la flecha
  (`edit.hit_marker_part` = "arrow": mas cerca de ella que del borde del recuadro) mueve solo la flecha, incluso
  sin haber seleccionado el marcador antes. Mover el marcador por su borde arrastra tambien una flecha propia.
- Los puntos de las flechas se congelan al empezar el gesto (`controller._press_arrows`): durante el arrastre
  no se recalculan. Cada gesto es UN paso de deshacer.
- Elegir un lado en el panel pide la flecha AUTOMATICA de ese lado (suelta la propia); el boton de restablecer
  del lado y "Recolocar flecha" (solo visible con flecha propia) la devuelven a automatica.
- `"arrow_start"`/`"arrow_tip"` en el JSON; si falta o es invalido uno de los dos, ninguno cuenta.

### Herramientas que se quedan activas

- `controller.STICKY_TOOLS` = Marcador, Recuadro, Resaltar, Flecha, Paso, Pixelar y Lupa: tras dibujar, la
  anotacion nueva queda seleccionada (su panel visible y editable) y la herramienta SIGUE activa, para dibujar
  otra sin volver a elegirla. El texto no (abre su editor): vuelve a Seleccionar. Se sale con Esc (la ultima
  anotacion queda seleccionada; un segundo Esc deselecciona) o eligiendo otra herramienta.
- Con una herramienta activa, arrastrar sobre algo ya dibujado crea otra anotacion en vez de seleccionarlo: para
  mover o redimensionar se sale a Seleccionar. Esc a mitad de un gesto lo cancela y sale de la herramienta.
- Los tooltips de esas herramientas lo avisan. Los tests que dibujaban y luego editaban dan por hecho el cambio
  con `tab.tool_buttons[Tool.SELECT].click()` despues de dibujar.

### Paso numerado: forma, colores, tamano y resplandor

- `StepBadge` suma `shape` (`StepShape`: circulo, cuadrado, cuadrado redondeado, rombo), `fill_color`,
  `number_color`, `size` (radio a escala 1, 20), `number_size` (None = automatico, proporcional: 17/20 del
  radio), `border_width` (2.5), `glow` y `glow_color`. `color` sigue siendo el borde y, si `number_color` es None,
  tambien el numero. Con los valores por defecto el dibujo es identico al de siempre (hay un test que lo fija).
- El rombo usa semidiagonal = 1.25 x radio (misma area que el circulo); `primitives.step_extent` da el
  semi-ancho de cada forma y lo usan la seleccion, las cajas y `item_bounds`. El clic respeta la forma (circulo:
  distancia; cuadrados: caja; rombo: |dx| + |dy|).
- Resplandor: los 9 anillos del marcador siguiendo la forma (el del rombo se ensancha `o * raiz(2)`), debajo del
  paso. Panel: forma, tres colores (doble clic en la etiqueta = valor de fabrica), tamano, tamano del numero
  ("Auto" = 0), grosor y resplandor, todos con restablecer.
- No hay asas de tamano en el lienzo (solo el panel). Los pasos nuevos salen siempre con el estilo de fabrica.

### Linea / conector y estilos de linea

- No hay una anotacion nueva: `Arrow` suma `head_start`/`head_end` (`HeadStyle`: ninguna, flecha, punto),
  `line_style` (`LineStyle`: continua, de rayas, de puntos, raya y punto) y `width` (grosor a escala 1, 5 por
  defecto). La herramienta **Linea** crea una `Arrow` con `head_end=NONE` (una linea recta, util de conector); sin
  puntas en ningun extremo el panel la titula "Linea", si no "Flecha". Seleccion, asas, mover y deshacer son
  los de la flecha. Un dato invalido o ausente del JSON usa el de siempre (flecha con punta final, continua, 5).
- Infraestructura comun, tambien para la lupa: `primitives.dash_pattern(estilo, grosor)` devuelve (rayas, remate).
  Las rayas se miden en MULTIPLOS DEL GROSOR (de rayas 3w/2w, de puntos ~0/2w con remate redondo, raya-punto
  2w/2.5w/~0/2.5w), asi se ven proporcionadas con cualquier grosor. `PLine`, `PRect`, `PCircle` y `PEllipse`
  tienen `dash` (tupla de cualquier largo par) y `cap` ("butt" o "round"); el SVG escribe `stroke-dasharray` con
  3 decimales y `stroke-linecap`; el pintor de Qt usa `QPen.setDashPattern` (en multiplos del grosor) y
  `RoundCap`. Hay un test que MIDE que resvg y Qt dejan la misma proporcion de tinta por estilo.
- La punta sigue al grosor (x0.5 a x3 de la de 13 px) y el resplandor de una linea de rayas lleva las mismas rayas.
- `ui/flow_layout.py`: la barra de herramientas es un `FlowLayout` (baja a una segunda fila si no cabe). Con la
  herramienta nueva la fila sola obligaba a la ventana a medir 1704 px; ahora el minimo es ~1292 (lo fija la
  barra superior). La etiqueta de ayuda del zoom se recorta en ventanas estrechas.

### Lupa: marco, origen y conector independientes

- `Magnifier` suma `frame_style`, `source_color/width/style` y `connector_color/width/style`. Color None = el
  del marco; grosor None = "Auto" = la mitad del grosor del marco (como siempre); estilos de siempre: marco
  continuo, origen de rayas, conector continuo. Con los valores por defecto el dibujo es identico (el origen de
  rayas de 6/4 px sale de `dash_pattern(DASHED, 2)`).
- El contorno navy que da contraste (60 % de opacidad, ancho + 2) es SIEMPRE continuo, incluso bajo rayas o
  puntos: es parte del diseno de la lupa. El del conector circular son dos tangentes con el mismo estilo.
- Panel: secciones (Marco del lente, Zona de origen, Conector, Resplandor) con color, grosor y estilo, todos con
  restablecer; sin conector se ocultan los controles del conector. El panel ahora esta en un `QScrollArea` y las
  paginas que no se ven no cuentan para su alto (`_fit_page_size`).

### Texto: color de la letra, opacidad y estilos "Alerta" / "Alerta 2" / "Nota 2"

- `TextLabel.opacity` (0 a 1; 1 en el modelo y en un JSON viejo sin la clave) atenua TODA la etiqueta: letra, fondo y borde. El fondo ademas
  conserva su `bg_opacity` propio (queda `bg_opacity * opacity`). `PText.opacity` es nuevo; el SVG escribe
  `opacity="..."` en el `<text>` solo si es menor a 1 (al 100 % el SVG es identico al de siempre) y en una letra
  con contorno atenua letra y contorno juntos. El pintor de Qt usa `setOpacity`. Un JSON viejo sin la clave abre
  al 100 %; un valor invalido tambien.
- El panel de texto suma "Color letra" (valor de fabrica `#F1EBDF`; boton "Marca" y doble clic en la etiqueta
  lo restablecen) y "Opacidad" (0 a 100 %, con restablecer). `_ColorRow` acepta ahora el texto y el tooltip de su
  boton de restablecer.
- `TEXT_PRESETS` suma `alerta2` (fondo `#D32F2F`, borde `#8E1B1B`, letra blanca, mismo borde de 3 px que Alerta)
  y `nota2` (fondo `#FFF3A3`, borde `#E0C84A`, letra `#333333`, mismo borde que Nota). Los presets solo fijan
  colores: tamano, alineacion, negrita y opacidad se conservan al elegirlos. Aparecen en el combo "Estilo" junto
  a Nota y Alerta (`PRESET_LABELS`). Las claves no cambiaron (compatibilidad); los NOMBRES se intercambiaron el
  2026-12-18: `alerta2` se llama "Alerta" (el rojo #D32F2F) y es el estilo por defecto de Texto y del pico de Llave;
  `alerta` se llama "Alerta 2" (fondo de tarjeta con borde #621132). Las etiquetas nuevas y el texto de Llave nacen
  con opacidad 80 % (`style.TEXT_DEFAULT_OPACITY`); el restablecer de "Opacidad" en los dos paneles vuelve a 80 %.
- Error corregido de paso: al envolver el panel en un `QScrollArea` la pagina se estiraba y el formulario
  repartia el espacio sobrante entre sus filas; ahora la pagina va en un contenedor con relleno debajo.

## Portada: subtitulo

- `CoverConfig` suma `subtitle_position` (abajo-derecha, abajo-izquierda, abajo-centro), `subtitle_text_color`
  (`#F1EBDF`), `subtitle_bg_color` (`#1B3350`), `subtitle_bg_opacity` (0.90), `subtitle_border_color` (`#2F80D6`),
  `subtitle_border_width` (2 px, 0 a 12) y `subtitle_font_size` (36). Van en los presets (`config_to_dict`); un
  preset viejo abre con estos valores, y una posicion desconocida usa la de siempre. El TEXTO del subtitulo no
  es parte del preset (igual que el titulo).
- `geometry.compute_subtitle_layout(config, texto, measure)` devuelve la franja ya resuelta (`SubtitleLayout`)
  o None si el texto esta vacio. Reutiliza `wrap_title` (la misma logica del titulo: parte en dos lineas y, si
  aun asi no cabe, achica la letra) y `layout_text_lines`; ultimo recurso: achica proporcionalmente. El margen al
  borde es 24 px a 1584 px de ancho y escala con el lienzo. El texto se respeta tal cual (no pasa por
  `normalize_title`). Nunca se sale del lienzo (hay un test con textos absurdos en cada posicion).
- `build_svg(..., subtitle=layout)` agrega UN solo `<rect>` redondeado (sin acento en L ni sombra) y el texto,
  encima del titulo. La opacidad es solo del `fill-opacity`; el borde y el texto van al 100 %. El borde se
  dibuja HACIA ADENTRO de la caja, asi el tamano y la posicion de la franja no cambian con el grosor.
- La vista previa (`PreviewWidget.request_render(..., subtitle)`) y la exportacion usan el mismo `build_svg` y
  el mismo rasterizador (`resvg`; el proyecto no usa cairosvg): hay un test de que dan los mismos bytes.

### Lupa: resplandor del conector

- `Magnifier.connector_glow` (apagado por defecto en el modelo y en un proyecto viejo; la lupa NUEVA nace con el encendido, como el
  resplandor del lente, el conector `#621132` y trazado con codo; su color es `glow_color`, el mismo del resplandor del lente). Es un
  halo de 9 lineas apiladas por segmento (la mas ancha y tenue primero), con el mismo alcance y progresion que los
  anillos del lente (`style.GLOW_RINGS`, opacidad x `CONNECTOR_GLOW_STRENGTH`). Llevan las rayas y el remate del
  conector y van DEBAJO de su contorno navy y de su trazo. Se probo primero la franja simple de las flechas (30 %) y
  se veia demasiado tenue sobre un conector delgado. Sin conector no hay halo. El panel tiene "Resplandor del
  lente" y "Resplandor del conector"; el color se ve si cualquiera de los dos esta activo.

### Portada: arrastrar el subtitulo (y el bug de la banda)

- `CoverConfig.subtitle_x/subtitle_y`: esquina superior izquierda elegida arrastrando (None = la del combo; cada eje
  es independiente desde 2026-12-09 y un valor danado en un preset se ignora solo en ese eje). `compute_subtitle_layout`
  la respeta y la limita al lienzo. Elegir una posicion en el combo la suelta; el boton "Volver a la posicion
  automatica" tambien: vuelven a la posicion de fabrica (X segun el combo, Y = `DEFAULT_SUBTITLE_Y`), no al borde.
  Se redondea a pixeles enteros: un borde de 2 px entre dos pixeles sale difuso.
- `PreviewWidget` conoce el rect de la banda y el del subtitulo (la senal `finished` ahora trae los dos) y decide
  que se arrastra con `_target_at`: el subtitulo gana si se solapan (esta dibujado encima). Emite
  `bandRepositioned` o `subtitleRepositioned`.
- BUG (existia desde el primer commit del arrastre): `_on_band_dragged` actualizaba la configuracion pero NUNCA pedia
  redibujar (`SliderSpinBox.set_value` bloquea las senales), asi que tras el primer arrastre la vista previa se
  quedaba en la primera posicion y la zona "agarrable" (calculada con la imagen vieja) no coincidia: el titulo
  parecia trabado. Ahora ambos manejadores llaman a `_trigger_preview_render()` (el render coalesce los pedidos).
  `tests/test_cover_drag.py` lo cubre con renders reales en el hilo.

### Portada: subtitulo con degradado, contorno del texto y coordenadas

- `CoverConfig` suma `subtitle_gradient` (apagado), `subtitle_bg_color2` (`#3182DF`, el azul de acento de la marca),
  `subtitle_gradient_direction` (`GradientDirection`: horizontal, vertical, diagonal), `subtitle_outline_enabled`
  (apagado) y `subtitle_outline_color` (`#B38E5D`, el del titulo). Presets viejos abren con los defaults; en
  `config_from_dict` un color que no sea `#RRGGBB`, un booleano que no sea booleano o una direccion desconocida usan
  el valor de siempre.
- Degradado: UN `linearGradient` (`subtitleGradient`) de dos colores, del `subtitle_bg_color` al `bg_color2`, con el
  vector (0,0)-(1,0) / (0,0)-(0,1) / (0,0)-(1,1) segun la direccion. Rellena el rectangulo con
  `fill="url(#subtitleGradient)"` y la `fill-opacity` del fondo aplica a los dos colores; el borde y el texto siguen
  al 100 %. Es bicolor por ahora; para mas colores bastaria con que el modelo pase a una lista de paradas.
  Boton "Colores de marca (banda -> acento)": primer color = color de la banda, segundo = el del acento.
- Contorno del texto: `stroke` + `paint-order="stroke fill"` con el grosor automatico del titulo
  (`max(2, tamano * 0.02)`), `stroke-linejoin="round"`. Es independiente del "Grosor del contorno", que es el borde
  de la franja.
- Coordenadas: X / Y (esquina superior izquierda de la franja, px del lienzo) y cuatro botones de flecha que la
  mueven de a N px (por defecto 10; derecha + abajo = diagonal). Siempre muestran donde esta la franja (automatica,
  arrastrada o escrita: `_sync_subtitle_position_spins`), con limites dinamicos para que no salga del lienzo, y se
  apagan sin texto de subtitulo. Escribirlas fija `subtitle_x/y` (se guardan en el preset). Los numeros de varios
  digitos se aplican al terminar de teclear (`keyboardTracking` apagado). Los botones reutilizan
  `_on_subtitle_dragged` (redondeo a px enteros y limite al lienzo).
- Maquetacion: las filas nuevas hicieron el panel izquierdo mas ancho que su zona y se recortaba por la derecha; los
  botones de flecha son de 30 px y el panel tiene ancho minimo 490 (maximo 540). El test compara el ancho del grupo
  Subtitulo contra el de los demas grupos (un numero fijo cambia con las fuentes de cada plataforma).

### Colores personalizados que se guardan entre sesiones

- Bug (no causado por los cambios del proyecto): el selector de color de Qt guarda los "colores personalizados" solo
  en memoria (16 espacios que arrancan en blanco en cada sesion) y la app no los guardaba en ningun lado. En Windows
  este Qt usa su propio dialogo, no el nativo, asi que `QColorDialog.setCustomColor` / `customColor` mandan.
- `core/user_settings.py` (sin Qt): guarda los 16 espacios en `custom_colors.json` dentro de la carpeta de datos del
  USUARIO (`%APPDATA%\Cover Studio`; `$XDG_CONFIG_HOME/cover-studio` fuera de Windows; la variable
  `COVER_STUDIO_HOME` la cambia). Escritura atomica (temporal + `os.replace`), tolerante a archivos danados (vacios, a
  medias, tipos raros: cada espacio invalido queda vacio y nunca impide abrir la app) y con `UserSettingsError` clara.
- `ui/widgets.py`: `restore_custom_colors()` (una vez por sesion, al abrir el selector por primera vez) y
  `persist_custom_colors()` (al cerrar el dialogo, tambien al cancelar, solo si cambio algo; un fallo al escribir
  avisa por stderr y sigue). `tests/conftest.py` aisla `COVER_STUDIO_HOME` en cada prueba: las pruebas nunca tocan el
  APPDATA real. Cambiar de equipo: basta copiar ese JSON.

### Portada: degradado en el borde del subtitulo

- `CoverConfig.subtitle_border_gradient` (apagado) y `subtitle_border_color2` (`#21B868`, el verde de la banda): el
  borde va de `subtitle_border_color` a `subtitle_border_color2` con su PROPIO `linearGradient`
  (`subtitleBorderGradient`), independiente del del relleno, y usa la misma direccion (horizontal, vertical o
  diagonal). Sigue al 100 % de opacidad. Con grosor 0 no se emite. Si ambos estan encendidos hay dos gradientes en un
  solo `<defs>`.
- Interfaz: "Degradado en el relleno" y "Degradado en el borde", cada uno con su segundo color; la direccion y el
  boton "Colores de marca (banda / acento)" son comunes y solo se ven si alguno esta encendido. El boton pone el
  relleno de la banda al acento y el borde del acento a la banda (al reves, para que el borde se distinga); solo
  toca lo que esta encendido y, si no hay nada, enciende los dos.

### Colores de marca configurables (HECHO)

- `core/brand.py` (puro): `Brand(name, band, accent, text, outline, subtitle_bg, subtitle_border, mark, glow, lens, step,
  highlight)`, guardada en `brand.json` dentro de la carpeta de datos del USUARIO (`user_data_dir()`, la misma de los
  colores personalizados; `COVER_STUDIO_HOME` la cambia). Sin archivo, o con uno danado, la marca es Excel Solutions con
  EXACTAMENTE los valores de siempre (hay un test que lo exige): nada cambia hasta que alguien guarda la suya.
- Alimenta los valores POR DEFECTO, no lo ya hecho: `default_cover_config()` (CoverConfig con los colores de la marca;
  `band` tambien cierra el degradado del borde del subtitulo y `accent` el del relleno) y `brand_palette()` (Palette de
  los documentos NUEVOS de Anotar y de "Restaurar colores de marca"; `mark` = recuadro, flecha y lapiz). La ventana
  principal usa `default_cover_config()` al arrancar, en "Restablecer todo" y en "Restaurar colores de marca" (que ahora
  tambien restaura los colores del subtitulo); el titulo de la ventana lleva el nombre de la marca.
- NO cambian los proyectos de Anotar ya guardados (llevan su paleta completa) ni los presets (llevan sus colores):
  `palette_from_dict` sigue cayendo a la paleta incorporada, no a la de la marca.
- UI: `ui/brand_dialog.py` ("Editar colores de marca..." en Portada y en el panel de Anotar). Casilla "Aplicar ahora" (apagada
  por defecto) para actualizar ya el diseno de Portada y la captura abierta; sin ella solo cambian los valores por defecto.
- Carga con cache por (ruta, mtime, tamano): se consulta en cada seleccion del panel de Anotar, y editar el archivo a mano
  se nota sin reiniciar. Escritura atomica compartida (`user_settings.write_text_atomic`).
- Limites: la marca no toca tipografia, tamanos ni las `style.*` internas (p. ej. los presets de texto de Anotar y los
  colores del resaltador rapido); si hace falta, se agregan como colores con nombre nuevos en `Brand`.

### Lupa: rectangular por defecto

- `Magnifier.shape` por defecto es `LensShape.ROUNDED` (rectangular; era circular) y el restablecer de "Forma" del
  panel vuelve a ella. Solo cambia la lupa NUEVA: los proyectos guardados traen su forma explicita y abren igual.

### Lapiz y resaltador libre (trazo a mano alzada)

- **Modelo**: `Stroke(id, points, color, mode, width, opacity, glow, glow_color)`; `PenMode` = `PEN` (opaco),
  `MARKER` (`multiply`, para capturas claras: el texto negro sigue legible) y `OVERLAY` (translucido, para oscuras),
  igual que `HighlightMode`. Dos botones (Lapiz / Resaltador libre) crean el trazo; el modo se cambia en el panel.
- **Captura del gesto** (`controller.py`): se acumulan los puntos crudos del mouse (separacion minima, tope
  `MAX_LIVE_POINTS`) y se ve en vivo. AL SOLTAR, `freehand.process` los reduce: `decimate` (<=1500) -> suavizado
  Chaikin (2 pasadas) -> Ramer-Douglas-Peucker iterativo (tolerancia 0.8 px). Un circulo dibujado con ~700 puntos
  queda en unas decenas, con error radial < 1.6 px. El gesto completo es UN paso de deshacer; un clic o temblor
  (longitud < 3 px) no deja trazo.
- **Dibujo**: se guardan solo los puntos de control; la curva (Catmull-Rom centripeta, `freehand.flatten`) la calculan
  `primitives.stroke_primitives` para los DOS pintores (Qt en pantalla y SVG->resvg al exportar) mediante `PPolyline`,
  asi coinciden pixel a pixel (hay tests de paridad). El resplandor son 9 polilineas apiladas, como el del conector.
- **Edicion** (`edit.py`): seleccion por distancia a la curva (<= grosor/2 + tolerancia), 8 tiradores de la caja de los
  puntos de control, mover y redimensionar (escala los puntos; tolera cajas de ancho/alto cero).
- **Proyecto** (`io.py`): `{"type":"stroke","points":[[x,y],...],...}`; puntos invalidos o mas de `MAX_POINTS` =
  proyecto danado (`AnnotateError`); modo/grosor/opacidad ausentes caen a sus valores por defecto.
- **Panel**: pagina propia (`_PAGE_STROKE`) con modo, color (por defecto el de la paleta: `pen` o `highlight`),
  grosor, opacidad y resplandor. Cambiar de modo es un solo paso: ajusta la opacidad y, al pasar entre lapiz y
  resaltador, el grosor (entre los dos resaltadores se conserva).
- Nota visual: el color de marca del lapiz (`#621132`) casi no se ve sobre capturas OSCURAS; ahi conviene cambiar el
  color del trazo (mismo comportamiento que flechas y recuadros).

### Foco (oscurecer / desenfocar todo menos una zona)

- **Modelo**: `Spotlight(id, rect, dim=0.55, blur=0.0, corner=0.0)`. `dim` (0..0.95) es la opacidad del negro que cubre
  el fondo, `blur` el radio del desenfoque gaussiano (px de la captura) y `corner` el radio de las esquinas de la zona.
  Oscurecer y desenfocar son independientes (se puede usar uno, el otro o los dos). Con `dim` y `blur` en 0 no hace nada.
- **Es del BITMAP, no una primitiva** (como el pixelado): `raster.apply_spotlight`. Orden del pipeline: captura ->
  pixelado (`apply_redactions`) -> recortes de las lupas (`lens_crops`, de la imagen SIN foco) -> foco -> anotaciones
  (por encima). Asi un dato pixelado sigue pixelado bajo el foco, las lupas salen claras (que es justo para lo que
  sirve oscurecer el fondo) y las anotaciones no quedan tapadas. Lo usan `svg.build_svg` (exportar/copiar) y
  `AnnotateTab.refresh` (vista previa; el foco se rehace solo si cambia el foco o un pixelado).
- **Uno por documento**: `raster.active_spotlight` toma el ULTIMO. El controlador (`_commit_spotlight`) hace que dibujar
  un foco nuevo reemplace al anterior en UN solo paso de deshacer (macro Quitar+Agregar); un arrastre minusculo no
  reemplaza nada. No es una herramienta pegajosa (`STICKY_TOOLS`): tras dibujar vuelve a Seleccionar.
- **Seleccion**: solo el BORDE de la zona responde al clic (si no, un foco grande taparia todo lo de debajo); el
  interior solo lo selecciona cuando no hay nada mas ahi. Tiene los 8 tiradores, mover y teclas de flecha.
- **Proyecto**: `{"type":"focus","rect":[...],"dim","blur","corner"}`; valores ausentes o fuera de rango caen a los de
  fabrica; sin `rect` es un proyecto danado.
- **Advertencia (UI)**: el panel y el tooltip dicen que desenfocar NO oculta datos confidenciales (un desenfoque se
  puede deshacer parcialmente); para anonimizar esta Pixelar.

### Escalar capturas (fase 1, sin IA)

- `core/annotate/upscale.py` (puro, Pillow): `upscale(img, factor, sharpen)` con `factor` en `FACTORS = (2, 3, 4)`:
  remuestreo LANCZOS y `UnsharpMask` (radio proporcional a la escala, umbral 1) solo sobre el color; el alfa se conserva.
  Tope de `MAX_OUTPUT_PIXELS` (100 MP), que se comprueba ANTES de reservar memoria. `save_upscaled` escribe a un
  temporal y renombra, solo PNG (sin transparencia se guarda como RGB, que pesa menos) y nunca pisa la captura original.
- UI: boton "Escalar" (menu: 2x, 3x, 4x y la casilla "Con nitidez") junto a Exportar. Pide el destino con el dialogo de
  guardar (por defecto `<nombre>@2x.png` junto a la captura). Escala la captura ORIGINAL, sin anotaciones, y NO cambia el
  documento abierto: el resultado se abre despues con "Abrir..." y se anota (el tamano de trazo se ajusta solo por el
  ancho de la imagen: `doc_scale`).
- Limite honesto: es remuestreo, no inventa detalle. Svei comparo Lightshot y la captura de Windows (ambas ~1255x853 a
  144 dpi): la resolucion es la misma, asi que la ganancia es de suavidad del texto al ampliar, no de informacion.
- Fase 2 (NO hecha, solo si hace falta): motor IA externo opcional (Real-ESRGAN ncnn); avisar de que una IA puede
  deformar digitos y letras, asi que no se usaria en capturas con cifras que importen.

### Resplandor ajustable: intensidad y grosor del halo

- `Marker`, `Arrow`, `StepBadge`, `Magnifier` y `Stroke` llevan `glow_strength` (intensidad, multiplica la opacidad) y
  `glow_size` (grosor del halo, multiplica el alcance). Ambos 1.0 = el resplandor de siempre, identico al pixel. La lupa usa
  los mismos valores para su lente y su conector.
- `style.glow_rings(strength, size)` es la UNICA fuente de los anillos: lo usan todos los bucles de `primitives.py` y la cota de
  `item_bounds`; `bounds.py` mide las primitivas, asi que `required_padding` y el recorte del export siguen al halo solos.
  `style.glow_ring_width(size)` ensancha cada anillo con el halo (si no, con 300 % se ven nueve lineas sueltas).
- La flecha (una sola capa, no anillos): la intensidad multiplica `ARROW_GLOW_OPACITY` y el grosor `ARROW_GLOW_EXTRA`.
- Rangos (`style.py`): intensidad 10-200 %, grosor 30-300 %. `io.py` recorta al rango y un proyecto viejo abre con 100 %/100 %.
- Panel: filas "Intensidad" y "Grosor del halo" (`_glow_rows`, con restablecer) visibles solo con el resplandor activo.

### Conector de la lupa: extremos parejos y asas arrastrables

- Automatico (`lens.connector_segments`): lente rectangular = recta entre los LADOS QUE SE MIRAN; si las dos cajas comparten al
  menos 25 % de ese lado el conector sale perfectamente horizontal/vertical (por la mitad del tramo compartido), si no une la
  mitad de un lado con la mitad del otro. Sin hueco (se tocan o solapan en las dos direcciones) no hay conector. Circulo
  (cono de tangentes) y ovalo (recta por los centros) siguen como antes.
- A mano: `Magnifier.connector_start` / `connector_end` = (u, v), fraccion 0..1 de la caja del origen / del lente, SIEMPRE en el
  borde (`lens.border_fraction` pega el punto soltado al borde; en ovalos, al perimetro). Al ser fracciones, siguen a la lupa
  al moverla, redimensionarla o cambiar el zoom. Cada extremo es independiente (`None` = automatico); con cualquiera puesto
  el conector es UNA sola linea (tambien en lentes circulares). `lens.connector_anchors` da donde estan hoy (asas).
- Asas `Handle.CONN_START/CONN_END` (circulos azules en el lienzo). El asa lateral del origen a menos de
  `edit.CONNECTOR_HANDLE_CLEARANCE` (12 px) de un extremo le cede el lugar (las esquinas siguen redimensionando).
  Un clic sobre la linea del conector selecciona la lupa (`hit_lens_part` -> "connector"; arrastrar mueve todo).
- Panel: boton "Recolocar conector" (solo con extremos a mano) -> `connector_start/end = None`, un paso de deshacer.
- Trazado en codo: `Magnifier.connector_route` (`ConnectorRoute.STRAIGHT` por defecto / `ELBOW`; selector "Trazado" en el
  panel). `lens.orthogonal_path(a, da, b, db)` arma el camino con tramos horizontales/verticales: Z si los dos extremos salen
  en el mismo eje y se miran (tramo del medio a la mitad), L si uno sale horizontal y el otro vertical, y si miran al mismo
  lado el codo sale `ELBOW_CLEARANCE` (20 px) de los dos. `da`/`db` = lado del que sale cada extremo (`_exit_direction`).
  En codo los ovalos salen por los puntos de sus ejes (mitades de los lados de su caja), no por la linea de centros. Alineados
  se reduce a una recta de 2 puntos (se dibuja como `PLine`).
- Dibujo: el codo es UN solo trazo `PPath` (puntos, inglete, rayas opcionales; Qt + SVG + cotas en `bounds.py`), por eso la
  esquina no tiene muesca y el resplandor translucido no se aclara donde se juntan los tramos. `connector_segments` devuelve
  sus pares consecutivos (clic y cotas siguen funcionando). Las asas quedan en los extremos del camino.

### Iconos vectoriales (check, cruz, alerta, info, pregunta, estrella, mas, menos)

- `Icon` (model.py): `kind` (`IconKind`), `style` (`IconStyle`: SEAL = sello relleno con simbolo claro, OUTLINE = contenedor claro
  con borde de color, SYMBOL = solo el simbolo con halo blanco), `color` (None = de fabrica, `style.ICON_COLORS`: check verde
  #21B868, cruz roja #D32F2F, alerta ambar, info azul, pregunta violeta, estrella dorada, mas verde, menos rojo), `glyph_color`
  (None = automatico), `size` (radio a escala 1, 8-120), `ring` (borde blanco fino), y el resplandor (`glow*`, mismos campos
  que el Paso).
- Geometria pura en `core/annotate/icons.py` (coordenadas unitarias; sin Qt): `glyph(kind)` (trazos + puntos),
  `container_polygon(kind)` (triangulo de la alerta, estrella; None = circulo). Todo cabe en el CUADRADO unitario, que es la caja
  de seleccion. `primitives.icon_primitives` arma las capas: resplandor, borde blanco, contenedor, simbolo. Usa solo primitivas
  que ya existian (PCircle, PPolygon, PPolyline de remate redondo), asi que Qt y resvg lo dibujan igual (hay prueba de paridad de
  pixeles de las 24 combinaciones). Un circulo no tiene opacidad de relleno: los discos translucidos del resplandor del
  simbolo se pintan como trazo grueso (`_soft_disc`). El resplandor del triangulo y la estrella es el contorno engrosado en
  capas (si se escalara el poligono saldria desparejo).
- Sin contenedor (SYMBOL) el simbolo se agranda x1.4 (`ICON_SYMBOL_BOOST`); la estrella siempre lleva contenedor (no tiene otro simbolo).
- Herramientas: `Tool.CHECK`, `Tool.CROSS` (botones propios con miniatura) y `Tool.ICON` (boton con menu para los otros seis; el
  elegido es `controller.icon_kind`, arranca en Alerta). Las tres se repiten tras colocar (STICKY). Los iconos nuevos heredan el
  ULTIMO estilo elegido en el panel (`controller.icon_style`, `set_icon_defaults`, senal `iconDefaultsChanged`).
- Panel: pagina `_PAGE_ICON` (icono con miniatura, estilo, color, simbolo, tamano, borde blanco, resplandor con intensidad y
  grosor). Las miniaturas salen de `ui/annotate/icon_pixmap.py`, que pinta con las MISMAS primitivas.
- Pendiente: asa de tamano en el lienzo (hoy el tamano es solo del panel, como el Paso); la fase B (emojis de Windows como
  stickers: Qt rasteriza el glifo con Segoe UI Emoji y se incrusta como imagen; Texto con emojis hoy se ve en color al exportar
  pero en monocromo en pantalla y su caja no mide su ancho).

### Seleccion multiple, alinear y distribuir

- Controlador: `_selected` (lista de ids; la ultima es la "principal"). `selected_ids`, `selected_items()`, `select_many`,
  `toggle_selected` (Ctrl o Shift + clic), `select_all` (Ctrl + A). OJO: `selected_item()` devuelve la anotacion SOLO si hay
  exactamente una (con varias es None), asi que `edit_selected`, las paginas de propiedades y los gestos de redimensionar siguen
  siendo de una sola; `selected_id` sigue existiendo (solo lectura, la principal).
- Gestos en la herramienta Seleccionar (`_press_select`, parametro `additive`): Ctrl/Shift + clic suma o quita SIN arrastre; clic en
  un hueco empieza el RECTANGULO de seleccion (`_mode == "marquee"`, `controller.marquee`, senal `marqueeChanged`; selecciona en vivo lo
  que toca, `items_in_rect`; el foco solo si lo contiene; con Ctrl/Shift suma a lo ya seleccionado; un clic sin arrastrar deselecciona);
  arrastrar una de varias seleccionadas las mueve a todas (`_mode == "move_group"`).
- Deshacer: `_MultiReplaceCommand` (varias anotaciones, UN paso; con `merge_id` las rachas de flechas del teclado se fusionan) para
  mover un grupo, empujar con el teclado, alinear y distribuir; borrar varias es un macro (`Borrar`) de `_RemoveCommand` de la ultima a
  la primera para que al deshacer cada una vuelva a su lugar.
- `core/annotate/align.py` (puro): `align_deltas(cajas, Align)` contra la caja que envuelve a TODAS (como Photoshop) y
  `distribute_deltas(cajas, Distribute)` (3 o mas: mismo hueco entre vecinas, las de los extremos no se mueven; ordena por posicion).
  Las cajas son `edit.selection_rect`. De la lupa solo se mueve el LENTE (`part="lens"`); un marcador va con su flecha a mano.
- Panel: pagina `_PAGE_MULTI` con el conteo, 6 botones de alinear y 2 de distribuir (iconos dibujados en `ui/annotate/align_icons.py`;
  distribuir se desactiva con menos de tres). El lienzo pinta la caja de cada una y la del conjunto (`_paint_multi_selection`) y el
  rectangulo (`_paint_marquee`).
- Alinear contra la IMAGEN: `align_deltas(cajas, modo, reference=Rect)` alinea cada caja contra `reference` (por separado, tambien
  una sola); el controlador usa `doc.view` (la parte que se exporta si hay recorte). `align_selected(modo, to_image=False)`: una sola
  seleccionada SIEMPRE va contra la imagen; con varias el selector "Respecto a la seleccion / la imagen" decide. La barra
  "Alinear" (`_align_strip`, `_sync_align_strip`) es COMPARTIDA: vive entre el titulo y las paginas del panel, visible con 1 o mas
  seleccionadas (menos en Recortar); la pagina multiple solo conserva distribuir.
- Pendiente: asas de tamano para varias; igualar tamanos.
- **Cambiar el formato de varias a la vez**: con 2 o mas seleccionadas DEL MISMO TIPO (varios pasos, varias flechas...) el panel muestra la
  pagina de propiedades de ese tipo (titulo "Paso numerado (3 seleccionados)") y cada cambio se aplica a todas. `controller.edit_target()` es
  la principal (la ultima que se sumo) si todas son del mismo tipo y None si hay tipos mezclados; `selected_item()` sigue siendo solo
  "exactamente una". `edit_selected` arma un `_MultiReplaceCommand` con los campos editados (`fields`): UN paso de deshacer para todas, y
  solo se fusionan ajustes seguidos del MISMO campo. Solo entran las que de verdad cambian. Los controles se llenan con la principal (su
  boton de restablecer tambien la mira). Lo que es de cada una se oculta en grupo: el numero del Paso, el texto de la etiqueta, "Tamano
  real", "Recolocar flecha / lupa / conector". Con tipos mezclados sigue la pagina `_PAGE_MULTI` (solo alinear y distribuir). "Distribuir"
  ahora vive en la barra compartida de alinear (visible con 2 o mas), no en esa pagina.

### Flecha y linea con codo

- `Arrow.route` (`ConnectorRoute`, el mismo de la lupa: recta o `ELBOW`) y `Arrow.elbow_vertical_first` (False: sale en horizontal y llega
  en vertical; True: al reves). Es UN codo en angulo recto entre `start` y `end` (la L); si estan alineados se reduce a la recta.
  `primitives.arrow_path(a)` da los puntos (reusa `lens.orthogonal_path`).
- Dibujo: el cuerpo (y su resplandor) es UN `PPath`, asi la esquina no tiene muesca; las puntas miran por el tramo en que termina el
  camino (la final por el ultimo, la inicial hacia afuera del primero). Las rayas viajan en el camino. Sin codo el dibujo es identico.
- Seleccion: el clic acepta cualquiera de los dos tramos (`edit.hit_item`); las asas siguen en `start` y `end`. JSON: `"route"` y
  `"elbow_vertical_first"`; ausentes o invalidos = recta. Panel: "Trazado" (Recto / Con codo) y "Codo: salir en vertical".
- La flecha automatica del Marcador no lleva codo (solo `Arrow`, que es tambien la herramienta Linea).
- **Z (dos esquinas)**: `Arrow.elbow_z` (False = L) y `Arrow.elbow_split` (0.5 = tramo del medio a la mitad del recorrido; rango
  -1..2, `style.MIN_ELBOW_SPLIT`/`MAX_ELBOW_SPLIT`). Sale y
  llega en el mismo eje: horizontal-vertical-horizontal, o con `elbow_vertical_first` vertical-horizontal-vertical. En 0 o 1 degenera en
  L y alineada en recta (`lens.simplify_path` quita puntos repetidos). Panel: "Forma del codo" (L / Z) y "Tramo del medio" (-100 a 200 %,
  solo en Z). En el lienzo, `Handle.MID` (circulo azul, en la mitad del tramo del medio; `edit.z_middle_handle`) se arrastra a lo largo del recorrido: solo
  cuenta la coordenada del eje en que se desplaza y a menos de `MID_SNAP` (3 %) del centro se pega a 0.5. **Arrastrarlo mas alla del inicio o
  del final (split fuera de 0..1) hace que el tramo del medio pase de largo y la Z invierta la direccion de su escalon**, en vez de quedarse
  pegada en 0 o 1 como una L deforme. No existe si
  no es Z o si inicio y final coinciden en ese eje. Un arrastre es UN paso de deshacer.

### Pegar encima (imagen pegada sobre la captura) — fase 1

- **Uso**: Ctrl+Shift+V (y el boton "Pegar encima" de la fila de herramientas) pega la imagen del portapapeles ENCIMA de la captura
  abierta; Ctrl+V sigue REEMPLAZANDO la captura. Tambien acepta un archivo de imagen copiado (se usa tal cual, sin copiarlo). Una imagen
  del portapapeles se guarda en `Imagenes/Cover Studio/pegada-<fecha>.png` (`-2`, `-3`... si dos pegados caen en el mismo segundo:
  el proyecto REFERENCIA el archivo, pisarlo corromperia el primero). Caso de uso: el recorte de un menu que ya no se ve al abrir otro.
- **Modelo**: `ImageOverlay(id, path, size, rect, opacity, corner, shadow, shadow_strength, border)`. `size` es el tamano ORIGINAL
  (proporcion y "Tamano real"); `rect` donde va, en px de la captura. Se agrega con `EditController.add_overlay` (un paso de deshacer,
  queda seleccionada, vuelve a Seleccionar).
- **Es del BITMAP, no una primitiva** (como el pixelado y el foco): `raster.apply_overlays`. Pipeline: captura -> IMAGENES PEGADAS ->
  pixelado -> recortes de lupa -> foco -> anotaciones. Asi Pixelar tambien anonimiza lo pegado, la lupa puede ampliarlo y el foco lo
  oscurece; las flechas y recuadros quedan siempre encima. Lo usan `svg.build_svg` y `AnnotateTab.refresh` (la clave de cache incluye
  las imagenes y la escala, que mueve la sombra).
- **Tamano**: entra a tamano REAL (1:1, sin remuestrear), centrada en la parte visible (`overlay.initial_rect`); si cabe ENTERA
  (incluso justo, como una imagen del tamano del lienzo) se queda al 100 %, y solo si es mas grande que la zona visible se reduce al 90 %. Redimensionar CONSERVA la proporcion del original (`edit._resize_overlay`; Mayus mientras se arrastra = libre, via
  `controller.free_resize` que pone el lienzo en cada `mouseMove`; Mayus al PRESIONAR suma a la seleccion). Siempre se remuestrea
  desde el ORIGINAL con LANCZOS (`raster._overlay_picture`, con cache por archivo+mtime+tamano), nunca desde una copia ya reducida:
  agrandar, reducir y volver a agrandar no degrada. Agrandar suaviza (no hay bloques) pero ningun programa inventa pixeles: el panel lo
  dice ("Ampliada: se ve suavizada") y el boton "Tamano real (1:1)" regresa en un paso.
- **Sombra "flotante" (estilo menus de Windows 11)**: negro con el contorno de la imagen, desplazado hacia abajo y desenfocado
  (`style.OVERLAY_SHADOW_*`; las medidas son para escala 1 y se multiplican por `doc_scale`), intensidad 10-200 %. Mas esquinas
  redondeadas (px) y borde fino gris opcionales. Todo se compone en el bitmap.
- **Sombra e imagenes que se salen de la captura**: el bitmap compuesto mide lo mismo que la captura, asi que lo que cuelga se recorta
  en su borde... salvo en el MARGEN EXTRA: ver "Pegar encima: marco del margen extra" mas abajo.
- **Seleccion**: la imagen va DEBAJO de las anotaciones: `edit.hit_test` le da la ultima prioridad (primero cualquier otra anotacion,
  luego las imagenes, y al final el interior de un marcador). Se alinea con la barra de alinear y se borra como cualquiera.
- **Proyecto**: `{"type":"image","path","size":[w,h],"rect",...}`; ruta ausente o tamano invalido = proyecto danado; valores
  fuera de rango caen a los de fabrica. Si el archivo ya no existe se OMITE y se avisa una vez en la barra de estado
  (`raster.missing_overlays`); si vuelve a aparecer se dibuja de nuevo.
- **Trampa que costo un bug**: las paginas del panel se registran con `addWidget` en el MISMO orden que sus indices `_PAGE_*`;
  registrar una en medio desplaza las demas y el panel muestra la pagina equivocada (los tests que solo comparan `currentIndex` no lo
  ven). Ahora hay un test que comprueba que cada indice apunta a su pagina.
- **Pendiente**: fase 3 (nuevo lienzo en blanco para componer varias capturas; pendiente de confirmar con el usuario). La fase B
  de iconos (emojis como stickers, que "se incrustan como imagen") puede reutilizar `ImageOverlay`.

### Menu de clic derecho y orden de las capas (fase 2)

- **Orden = el de `doc.items`** (lo ultimo se dibuja encima). `core/annotate/layers.py` (puro): `Order` (FRONT, BACK, FORWARD,
  BACKWARD), `reorder(items, selected, mode)`, `can_reorder`, `layer_of`. Tres grupos que se reordenan POR SEPARADO y devuelven sus
  elementos a las mismas posiciones de la lista: las IMAGENES PEGADAS (se componen en el bitmap y siempre quedan DEBAJO de las
  anotaciones: "traer al frente" solo las pone por encima de otras imagenes), las anotaciones (marcadores, flechas, texto, lupas...) y
  los que no se apilan visualmente (pixelado y foco: no tienen orden que cambiar). Varias seleccionadas conservan su orden relativo.
- Controlador: `reorder_selected(mode)` (UN paso, `_ReorderCommand` guarda el orden de ids antes y despues; si no cambiaria nada no
  agrega paso), `can_reorder(mode)`, `item_id_at`, `select_for_context_menu(punto, tol)`: el clic derecho conserva la seleccion si cae
  sobre una anotacion que ya estaba seleccionada (el menu actua sobre todas) y si no la cambia por la nueva; solo con la herramienta
  Seleccionar y sin un gesto en curso; en un hueco no hay menu.
- Menu: `ui/annotate/context_menu.py::build_context_menu(controller)` (cada accion lleva su clave en `data()`): una imagen pegada
  agrega "Sombra flotante" (casilla) y "Tamano real (1:1)"; para cualquier seleccion: Traer al frente, Subir un nivel, Bajar un nivel,
  Enviar atras (deshabilitadas si no cambiarian nada) y Borrar (con el conteo si son varias). Lo abre `AnnotateCanvas.contextMenuEvent`
  via `_exec_menu`, un punto de sustitucion: **un `QMenu.exec` real es modal y cuelga pytest** (y `monkeypatch` sobre `QMenu.exec` NO lo
  intercepta), asi que `tests/conftest.py` lo anula por defecto, igual que `_ask_discard`; las pruebas del menu lo registran.
- La pagina de propiedades de la imagen pegada tiene tambien los botones "Al frente" / "Atras".
- No hecho: atajos de teclado para el orden (Photoshop usa Ctrl+] y Ctrl+[), y un menu al hacer clic derecho en un hueco (p. ej. "Pegar
  encima").

### Lienzo en blanco (fase 3 de Pegar encima)

- **Uso**: boton "Lienzo en blanco" (fila de herramientas, siempre activo): un dialogo pide tamano y color de fondo y crea una captura
  base LISA. No es un tipo nuevo de documento: es un PNG normal en `Imagenes/Cover Studio/lienzo-<fecha>.png` que se abre como cualquier
  captura (anotar, Pegar encima, exportar, guardar proyecto: todo igual). Con una imagen en el portapapeles, el dialogo arranca en "Como
  la imagen del portapapeles" y, como una imagen que cabe justo se queda al 100 %, pegarla despues la deja exactamente encajada.
- `core/annotate/blank.py` (puro): `validate_size` (enteros, de 64 a 8000 px por lado, tope de 36 MP), `create_blank(size, color, folder)`
  (escribe a un temporal y renombra; un tamano o color invalido no deja archivos), `unique_png_path(folder, prefix)` (nombres
  `-2`, `-3`... si caen en el mismo segundo: el proyecto REFERENCIA el archivo; lo comparten el lienzo y Pegar encima), `PRESETS`.
- `ui/annotate/blank_dialog.py`: preajustes (1920x1080, 1280x720, 1080x1080, 1080x1350), el del portapapeles (solo si su tamano es
  valido) y Personalizado (tocar ancho o alto a mano pasa solo a Personalizado); "Crear" se desactiva si pasa del tope y lo explica.
- `AnnotateTab.create_blank_canvas(size, color)`: crea el archivo y llama a `load_capture` (que pregunta por cambios sin guardar); si
  se cancela, BORRA el archivo recien creado (sin lienzos huerfanos). `_ask_blank_canvas` es el punto de sustitucion del dialogo
  modal: `tests/conftest.py` lo cancela por defecto.
- No hecho: fondo transparente (el PNG base es opaco), poder cambiar el tamano o el color de un lienzo ya creado (se crea otro) y un
  atajo de teclado (Ctrl+N es de "Nueva portada").

### Pegar encima: marco del margen extra (la sombra ya no se recorta en el borde)

- **Problema**: la sombra (y lo que cuelga) de una imagen pegada junto al borde se cortaba en el borde de la captura, y el "Margen extra"
  solo era un relleno liso (`CARD_FILL`) que no la dejaba salir.
- **Solucion**: `raster.overlay_frame(items, view, padding, scale)` arma el MARCO: una imagen del tamano del lienzo exportado (`view` mas
  el margen a cada lado), rellena con el color de la tarjeta y con las imagenes pegadas (y sus sombras) compuestas encima, con
  `apply_overlays(..., offset=(padding - view.x, padding - view.y))`. `svg.to_svg(..., frame=)` la dibuja EN LUGAR del `<rect>` liso y la
  captura tapa el centro; el lienzo (`AnnotateCanvas.set_content(..., frame=)`) pinta la misma imagen, asi que pantalla y exportacion
  coinciden. `AnnotateTab._refresh_frame` la rehace solo si cambian las imagenes, el margen, la zona exportada o la escala.
- **Solo existe cuando hace falta**: sin margen, sin imagenes, o con todo (sombra incluida) dentro de la zona exportada devuelve `None` y el
  SVG queda exactamente como siempre (un solo `<image>` y el `<rect>`). Con recorte, el marco rodea la zona recortada: lo que queda dentro de
  la captura pero fuera del recorte tambien se ve en el margen.
- **Dos medidas de sombra** (`core/annotate/overlay.py`, una sola fuente de verdad que usan raster y bounds): `shadow_margin(scale)` = lo que
  mide la CAPA que se compone (3 desviaciones + lo que cae), y `shadow_reach(scale)` = hasta donde se VE (2 desviaciones + lo que cae; en ese
  punto la sombra vale ~1 nivel de 255). `drawn_extent(item, scale)` = la caja que se ve (con sombra, inflada por `shadow_reach`).
- **"Cuanto margen hace falta"**: `bounds.item_box` ya devuelve `drawn_extent` para las `ImageOverlay`, asi que `required_padding` (el aviso
  "algo se recorta, agrega N px") cuenta lo que cuelga y la sombra visible, y `items_outside_view` avisa de una imagen fuera del recorte.
- **Sin margen todo sigue igual**: lo que cuelga se recorta en el borde de la captura (decision consciente: es como se "recorta" una imagen
  pegada arrastrandola fuera). El aviso de margen lo dice.
- **Ojo (privacidad)**: la parte de una imagen pegada que cuelga hacia el margen NO se puede pixelar (un Pixelar se acota a la captura). Se ve
  en pantalla igual que sale, asi que se nota; si hay datos sensibles, hay que meter la imagen en la captura.

### Flecha dinamica (estilo ShareX): cuerpo conico, curva, punta grande y sombra suave

- **Que es**: la flecha de siempre (linea de grosor parejo con punta triangular) sigue existiendo; ahora `Arrow` tiene campos NUEVOS, todos
  con valor por defecto = la flecha de hoy (un proyecto viejo abre identico): `body` (`ArrowBody.UNIFORM` / `TAPERED`), `head_size`
  (multiplicador de la punta, 0.5 a 3), `route=ConnectorRoute.CURVE` + `curve_bend` (-1 a 1) y `shadow` + `shadow_strength`.
- **La herramienta Flecha crea la DINAMICA** (cuerpo conico, grosor 7, punta x1.5, sombra); Linea y la flecha automatica del Marcador se
  quedan como estaban (`style.DYNAMIC_ARROW_WIDTH`, `DYNAMIC_HEAD_SIZE`). El "restablecer" del grosor y de la punta vuelve al valor de
  fabrica DEL CUERPO de esa flecha (`panel._arrow_factory`), y cambiar el cuerpo (un solo paso de deshacer) pasa grosor y punta al
  valor del cuerpo nuevo SOLO si estaban en el de fabrica del anterior (si los habias cambiado, se respetan).
- **Cuerpo conico**: `primitives.tapered_outline(ruta, grosor)` arma un POLIGONO por el camino (de `ARROW_TAIL_RATIO` = 18 % del grosor en la
  cola al grosor completo en la punta, creciendo con lo recorrido; en las esquinas del codo el desplazamiento sigue el inglete acotado a
  2x). Sin rayas (el selector de estilo se desactiva). El resplandor es el contorno ensanchado, como el de la punta.
- **Curva**: Bezier cuadratica con punto de control a `curve_bend` veces el largo, en perpendicular al centro de la cuerda (`curve_control`,
  `curve_points` la aplana ~1 punto cada 5 px). Como la curvatura es PROPORCIONAL al largo, mover un extremo no deforma el arco. Asa en el
  medio del arco (`Handle.MID`, `edit.curve_middle_handle` = `curve_apex`); arrastrarla fija la curvatura (acotada a +-1, y a menos de
  `CURVE_SNAP` de 0 queda recta). La seleccion y las cotas siguen el camino aplanado, y `selection_rect` usa el recorrido (no solo
  inicio y fin). `ConnectorRoute.CURVE` es solo de las flechas: la lupa lo trata como recto y su panel no lo ofrece
  (`ARROW_ROUTE_LABELS` vs `CONNECTOR_ROUTE_LABELS`).
- **Punta**: tamano = `ARROW_HEAD * escala * f(grosor) * head_size`; en una curva mira la tangente al final.
- **Sombra suave**: `_arrow_shadow` apila capas negras translucidas (6 anillos mas un nucleo, de la mas ancha al nucleo) desplazadas
  `ARROW_SHADOW_DY` hacia abajo, SIN filtros, asi Qt y SVG coinciden pixel a pixel (igual que el resplandor). Va debajo de todo; cuenta
  en `item_box` y en el margen necesario. Calibrada a ojo sobre fondo claro y oscuro (`ARROW_SHADOW_CORE`, `ARROW_SHADOW_RINGS`).
- **`PPolygon.fill_opacity`** (nuevo, 1.0 por defecto): la opacidad de un poligono era solo la de su BORDE; el nucleo de la sombra necesita
  un relleno translucido. Painter y SVG la respetan; con 1.0 el SVG no cambia. Un disco translucido (punta de punto) se dibuja como un
  trazo grueso desde el centro porque `PCircle` tampoco tiene opacidad de relleno.
- Panel de la flecha: Cuerpo (Parejo / Conico), Tamano de la punta, Trazado (Recto / Con codo / Curvo), Curvatura (solo en Curvo), Sombra
  suave + Intensidad (solo con sombra), ademas de lo de antes. Tests: `tests/test_annotate_arrow_dynamic.py` (incluye paridad Qt contra
  resvg de una flecha conica con sombra, una curva conica y una curva pareja).
- **Punta en vertice (2026-12-05)**: el palo llegaba hasta el vertice del triangulo; como el triangulo se estrecha a cero ahi y el palo es grueso
  y de remate plano, asomaba a los lados y la punta se veia roma al hacer zoom (en todas: Marcador, Flecha y Linea con punta). Ahora
  `_line_parts` acorta el camino con `_trim_route` (recorre los tramos: vale en codo y curva) `style.ARROW_SHAFT_INSET` (1.0) largos
  de punta en cada extremo que lleva punta de flecha (la de punto no: el circulo la tapa), de modo que el palo termina DENTRO del triangulo.
  Nunca se come mas del 45 % del largo. Sombra, resplandor y cuerpo conico usan el camino ya acortado; la seleccion y las asas siguen
  usando `arrow_path` completo. Tests: `tests/test_annotate_arrow_tip.py` (incluye una prueba de pixeles que falla sin el arreglo). Los
  tests que fijaban el extremo del palo (`test_annotate_primitives`, `_line`, `_arrow_elbow`, `_marker_arrow`) se actualizaron a proposito.
  Ojo: el `marker()` del skill social (`infographic_builder.py`) dibuja la flecha con el mismo defecto; no se toco.
- **Flecha del Marcador dinamica (2026-12-05)**: `Marker` suma `arrow_body`, `arrow_width`, `arrow_head_size`, `arrow_shadow` y
  `arrow_shadow_strength` (los mismos rasgos que `Arrow`; valores por defecto del MODELO = la flecha de siempre, un proyecto viejo abre
  identico). `marker_primitives` dibuja la flecha con `_line_parts`, asi que comparte conico, punta, sombra y la punta en vertice. La
  herramienta Marcador crea la dinamica (`DYNAMIC_*`); Recuadro y `Marcador sin flecha` no. La flecha AUTOMATICA se alarga con
  `marker_arrow_length_factor` (raiz del tamano relativo de la punta, minimo 1) y `resolve_arrow_side` pide ese espacio. Panel: Cuerpo,
  Grosor, Tamano de la punta y Sombra (solo si hay flecha); cambiar el cuerpo es UN paso y reacomoda grosor y punta si eran de fabrica
  (`_on_marker_body_changed`). Tests: `tests/test_annotate_marker_arrow_shape.py`. Curva y codo: ver el punto siguiente.
- **Trazado de la flecha del Marcador (2026-12-05)**: `Marker` suma `arrow_route` (`ConnectorRoute`: recta, con codo L/Z o curva),
  `arrow_elbow_vertical_first`, `arrow_elbow_z`, `arrow_elbow_split` y `arrow_curve_bend` (los mismos de `Arrow`; por defecto recta, un
  proyecto viejo abre identico; `io` cae al valor de siempre si el dato es invalido). NO se duplico la geometria: `primitives.marker_route_arrow(m,
  start, tip)` arma una `Arrow` temporal con esos campos y `marker_arrow_path` le pide su camino a `arrow_path`; `marker_primitives` pasa ese
  camino a `_line_parts` (que ya recorta el palo, hace el cuerpo conico y la sombra sobre cualquier camino). La flecha SIGUE guardandose como
  `(inicio, punta)` (`Arrows` en `edit`): el camino sale de esos dos puntos mas los campos de trazado. `edit`: el clic en la flecha mide la
  distancia al CAMINO (`_distance_to_path`, no a la cuerda), y el marcador suma el asa `Handle.MID` (apice de la curva o tramo del medio
  de la Z, las mismas funciones que la flecha suelta) cuyo arrastre (`_drag_route_handle`, compartido con `Arrow`) cambia `arrow_curve_bend`
  o `arrow_elbow_split` y deja la flecha como PROPIA (fija inicio y punta donde estaban). Panel: Trazado, Curvatura, Forma del codo, Tramo
  del medio y "salir en vertical", cada uno solo cuando aplica. La flecha AUTOMATICA es horizontal o vertical, asi que un codo sobre ella se ve
  recto hasta que se mueve la punta (lo dice el tooltip del Trazado; el texto de ayuda de la pagina no se alarga porque un texto largo ahi agranda el piso de alto de todo el panel y rompe `test_el_panel_tiene_scroll...`). La herramienta Marcador sigue creando la flecha recta. Tests:
  `tests/test_annotate_marker_arrow_route.py`.
- **Formas del Marcador (2026-12-18)**: `Marker.shape` (`MarkerShape`: `RECT` el de siempre, `CIRCLE` circulo inscrito,
  `SKETCH_OVAL` ovalo de pincel, ver abajo). Se eligen en el menu de los botones (renombrados "Marco con
  flecha" y "Marco"); la forma guarda en JSON (`shape`, ausente o invalida = rectangulo) y el hit-test, las asas, el resplandor y la
  flecha la respetan. Tests: `tests/test_annotate_marker_shapes.py`.
- **Ovalo de pincel (2026-12-21)**: el `SKETCH_OVAL` ya no es una linea de grosor parejo sino una brochada rellena
  (`core/annotate/brush_oval.py`, geometria pura): vuelta y media (`SKETCH_OVAL_SWEEP = 9.0` rad desde `SKETCH_OVAL_START`), con la
  punta roma y fina al empezar arriba a la izquierda, que engrosa, vuelve POR DENTRO sobre el inicio (los dos pasos se funden en
  una barra gruesa arriba) y sale en un rabito afilado hacia afuera por la derecha. El radio sigue `SKETCH_OVAL_RADIUS` (puntos
  avance/radio), el grosor maximo es `SKETCH_OVAL_WIDTH` veces el trazo del marco (limitado por el lado menor y por la curvatura para
  que un ovalo aplastado no se doble sobre si mismo) y el temblor depende del id. Sale como un `PPolygon` relleno que SE SOLAPA a si
  mismo: por eso el pintor de Qt lo dibuja con `Qt.WindingFill` (como el SVG, regla "no cero"); con la regla par-impar por defecto
  las dos pasadas dejarian un hueco. El resplandor sigue siendo anillos de `PPolyline` sobre la linea central. Los proyectos
  viejos con `sketch-oval` abren con la forma nueva (el dato es solo la forma).
- **Ovalo regular y giro (2026-12-22)**: `MarkerShape.OVAL` (ovalo con las proporciones del rectangulo). Los dos ovalos
  (`OVAL_SHAPES`) giran: `Marker.angle` (grados, horario, alrededor del centro de `rect`) y, solo en la brochada, `Marker.flip`
  (espejo, antes del giro). `rect` sigue siendo el marco SIN girar; lo que se ve sale de girar los puntos (`_place_oval`), y la
  flecha, los limites y la alineacion usan `marker_outline_box` (la caja derecha que envuelve el ovalo girado). En el lienzo: asa
  azul redonda sobre el ovalo (`Handle.ROTATE`, iman en multiplos de 45), las 8 asas y el cuadro punteado giran con el, el
  redimensionado se hace en el marco sin girar y deja quieto el lado opuesto, y el cursor de cada asa sigue su direccion. En el
  panel: "Rotacion" y "Invertir (espejo)". Rectangulo y circulo ignoran el angulo guardado.
- No hecho: asa de arrastre para el grosor o la punta en el lienzo; curva con dos asas (Bezier
  cubica) para formas en S.

### Llave, corchete, parentesis y cota (`Bracket`)

- **Que es**: una anotacion de DOS extremos como la flecha (`start`, `end`: el tramo que abarca) con un PICO a `depth` px hacia un lado u otro
  (`flip`), para senalar varias cosas a la vez. `kind` (`BracketKind`): LLAVE `{ }`, CORCHETE `[ ]`, PARENTESIS `( )` o COTA `|<->|`. Una sola
  herramienta ("Llave", pegajosa); la forma se cambia en el panel y esa queda como la de las llaves nuevas (`controller.bracket_kind`).
- **Geometria** (`core/annotate/bracket.py`, pura): se calcula en coordenadas LOCALES (x a lo largo del tramo, y hacia el pico, de 0 en el tramo a
  `depth`) y se lleva a la imagen con la direccion del tramo, asi funciona en cualquier angulo y lado (hay un test que compara contra la forma
  horizontal). Llave = dos cuartos de elipse de x-radio `min(depth / 2, L / 4)` (un tramo corto no la rompe: se angosta y conserva la
  profundidad), un tramo recto a media altura y un pico; corchete = tres lados con esquinas redondeadas; parentesis = Bezier cuadratica con el
  pico a `depth`; cota = dos lineas de extension (con un resalte) y la linea a `depth`, mas una punta de flecha pequena en cada extremo. Largo 0
  no dibuja nada. Todo se dibuja como `PPolyline` de trazo redondo (el patron del lapiz: Qt y SVG coinciden) y el resplandor es el halo en
  capas de siempre; el ajustable (intensidad y grosor del halo) aplica igual.
- **Contenido del pico** (`TipContent`: NADA / TEXTO / ICONO): `primitives.bracket_tip_item` devuelve un `TextLabel` o un `Icon` YA colocados FUERA de
  la forma, pasando el pico (separado `BRACKET_TIP_GAP`) en la direccion en que apunta, a cualquier angulo (se centra la caja contando cuanto se
  asoma en esa direccion). El texto reusa los presets de etiqueta (`label_preset`: Nota, Exito, Alerta, Alerta 2, Nota 2, Libre) y `label_size`; en
  el panel hay textos rapidos (`style.BRACKET_QUICK_TEXTS`: Total, Error, Paso 1, Paso 2, Ojo, Importante, Nota) o se escribe el propio. Apagar el
  pico (NADA) conserva el texto. En la COTA, un texto vacio muestra su MEDIDA ("290 px", en px de la captura). El icono reusa `IconKind` y
  `icon_primitives`: es el "spot" libre, y la puerta queda abierta a otros contenidos (sticker, imagen) agregando valores a `TipContent`.
- **Edicion**: asas START y END (como la flecha) y MID en el pico: arrastrarlo cambia la profundidad y, si cruza el tramo, el lado
  (`edit.resize_item`; soltar el asa donde esta deja la misma forma). Se selecciona por el trazo (con su mitad de grosor), por el texto o por el
  icono; la caja de seleccion incluye el texto; alinear, mover, editar varias a la vez y deshacer funcionan como en las demas. El texto del pico
  cuenta en `item_box` (y por tanto en `required_padding`).
- **Proyecto**: `{"type":"bracket", ...}` con todos los campos; lo ausente o invalido cae al de fabrica (`kind` BRACE, `tip` NADA, profundidad 28,
  texto "" ...), el texto se acota a 200 caracteres y un estilo desconocido cae a "nota".
- Panel (`_PAGE_BRACKET`): Forma, Profundidad (restablecer = la proporcional al largo), Invertir lado, Grosor, Color, Resplandor (con sus filas),
  En el pico (Nada / Texto / Icono) y, segun eso, Texto / Estilo / Tamano o Icono / Tamano del icono. Tests: `tests/test_annotate_bracket.py`
  (incluye paridad Qt contra resvg de las cuatro formas).
- No hecho: color propio del texto del pico (hoy lo da el preset), rayas en el trazo, una llave que se ajuste sola a lo seleccionado, y
  contenidos del pico distintos de texto e icono.

### Emoji como sello (`Emoji`) - fase B de los iconos (2026-12-05)

- **Que es**: una anotacion (`Emoji`: `center`, `char`, `size` = radio como el icono, `shadow`, `shadow_strength`) que dibuja un emoji de
  la fuente del sistema como IMAGEN. El proyecto guarda solo el CARACTER (`io`: `"type": "emoji"`; un `char` sin emoji cae al check).
  Es una anotacion normal: va por encima del bitmap, se ordena con las demas capas (Traer al frente...), se alinea, se mueve y se
  selecciona por su cuadro. **No tiene asas de tamano**: el tamano se cambia en el panel (igual que el icono).
- **Rasterizado** (`core/annotate/emoji.py`, sin Qt al importar): `render_emoji(char)` devuelve un RGBA cuadrado de `EMOJI_RENDER_PX` (320),
  cacheado por (caracter, tamano). Primero Qt (`QPainter.drawText` con Segoe UI Emoji / Apple Color Emoji / Noto Color Emoji; es lo que se
  ve en Win + . y da el estilo 3D de Windows 11), y si no hay aplicacion Qt con pantalla real (exportacion sin ventana, pruebas: la
  plataforma `offscreen` no tiene fuentes de emoji) Pillow con el archivo de la fuente (`seguiemj.ttf`...; sale PLANO, mas simple que el de
  Qt). Si nada funciona devuelve None y el sello no se dibuja (la exportacion sigue). `_normalize` recorta lo transparente y centra el glifo
  llenando `EMOJI_FILL` (94 %) del cuadro, asi todos ocupan lo mismo. `set_renderer` es el gancho de las pruebas.
- **Dibujo**: `primitives.emoji_primitives` = dos `PImage` rect: la sombra (`key=emoji.shadow_key(e)`, "emoji-<id>-shadow") y el emoji
  (`emoji.image_key(e)`, "emoji-<id>"). La sombra es la SILUETA del emoji desenfocada (`emoji.render_shadow(char, strength)`: alfa del
  glifo + desenfoque, con margen `EMOJI_SHADOW_PAD`, cacheada por (caracter, intensidad)), desplazada hacia abajo `EMOJI_SHADOW_DY`; asi
  sigue la forma de cada emoji (un disco gris se veia como una mancha). Las imagenes las aporta quien dibuja, igual que los recortes de
  las lupas: `emoji.emoji_images(items)` (emoji y, si `shadow`, su sombra) se mezcla con `lens_crops` en `svg.build_svg` y en
  `AnnotateTab._lens_images` (para Qt, convertida y cacheada). Qt y resvg pintan lo mismo (verificado exportando un PNG real).
- **Primer emoji** (`first_emoji`): de lo que se escribe o pega toma el primero con sus modificadores (tono de piel, VS16, ZWJ, banderas,
  teclas); texto sin emoji da "" (no se crea un sello con una letra). Sin `(c)`, `(R)` ni `TM`.
- **UI**: boton "Emoji" (`Tool.EMOJI`, sticky; el boton muestra el ultimo elegido) con la flecha que abre `ui/annotate/emoji_picker.py` en un `EmojiPickerDialog` (QDialog flotante, NO un QMenu: el menu se cerraba al abrirse el panel de Win + . y el emoji no se insertaba): rejilla
  de ~60 emojis utiles (`emoji.CURATED`: marcas, manos y caras, flechas, oficina, colores) y un cuadro para escribir o pegar otro (Win + .).
  Elegir uno activa la herramienta; el clic coloca el sello. Al cuadro "Otro" tambien se le puede pegar un emoji y se aplica solo al
  aparecer (sin esperar Enter); el cuadro de Win + . inserta el emoji ahi y se aplica igual. Panel (`_PAGE_EMOJI`): boton con el emoji (abre el mismo selector y cambia el
  del sello seleccionado), Tamano, Invertir (espejo horizontal), Sombra suave e Intensidad. Tests: `tests/test_annotate_emoji.py`.
- **Invertir emoji (espejo horizontal, 2026-12-18)**: `Emoji.flip` (False por defecto; JSON `flip`, ausente = False). La imagen y su
  sombra se dibujan en espejo (`emoji.emoji_images` usa una copia `FLIP_LEFT_RIGHT` cacheada; sirve igual para Qt y para el SVG). En el
  lienzo, el emoji seleccionado tiene un asa redonda azul `Handle.FLIP` a su lado (`edit.item_handles` la coloca del lado hacia donde mira:
  izquierda con `flip=False`, derecha con `flip=True`); al arrastrarla y cruzar el centro (`edit.resize_item`) el emoji se invierte, como el
  pico de la Llave. Tambien esta la casilla "Invertir (espejo horizontal)" en el panel.
- **Limites**: en otro sistema el emoji se ve distinto (depende de la fuente); en un equipo sin fuente de emoji no se ve (la exportacion
  avisa solo por el vacio). Giro, espejo y opacidad no existen (no se pidieron).

## Guardar copia anotada, duplicar y TAB (2026-12-06)

- **Nombres** (`core/annotate/naming.py`, `annotated_name`): el contrato antes/despues esta en el README; el editor del blog prefiere
  `<nombre>_anotada.<ext>`. `svg.default_output_path` (el sugerido de Exportar, `<nombre>-anotada.png`) se dejo como estaba.
- **`AnnotateTab.save_annotated_copy`** (`CTRL + SHIFT + S`): exporta (sin SVG) y guarda el sidecar. Capturas dentro de `captures_dir()`
  (pegadas y lienzos en blanco) preguntan una vez por captura; la ultima carpeta se guarda en `annotate.json`
  (`user_settings.load_last_copy_dir`). Si la ruta de salida es la captura abierta (abrio la `_anotada`) avisa y no escribe: las
  anotaciones se hornearian en la base y al reabrir saldrian dobles.
- **Duplicar** (`edit.duplicate_items`, `controller.duplicate_selected`, `CTRL + D` y clic derecho): un paso de deshacer, ids nuevos,
  corrimiento `DUPLICATE_OFFSET` escalado; un Paso toma el numero siguiente; el Foco no se duplica. NO es un portapapeles de
  anotaciones: no copia entre capturas (`CTRL + C` / `CTRL + V` siguen siendo de imagenes).
- **TAB**: `setTabChangesFocus(True)` en los dos `QPlainTextEdit` (texto de Anotar y titulo de Portada). Un cuadro de varias lineas
  nuevo debe llevarlo tambien.
- Tests: `tests/test_annotate_copy_and_duplicate.py`.

- **Barra**: "Guardar tambien el SVG" y "Abrir carpeta" viven en la fila del zoom: arriba no caben en pantallas de 1366 (`test_la_barra_superior_no_obliga_a_una_ventana_mas_ancha`).

## Formato del paso: 1, 1º, A, a, I, i (2026-12-06)

- `StepBadge.number` sigue siendo un entero; `numbering` (`StepNumbering`) solo dice como se escribe
  (`core/annotate/numbering.py::step_label`; despues de la Z sigue AA, AB, como las columnas de Excel).
- Cada formato cuenta su propia serie. Un paso nuevo sigue el formato del paso mas reciente (id mas alto);
  duplicar continua la serie del original. Cambiar el formato no cambia el numero.
- Con tamano automatico, un texto ancho (XXXVIII) se encoge hasta `STEP_LABEL_MAX_WIDTH`; los numeros y el
  tamano puesto a mano se dibujan como antes. Un proyecto sin `numbering` abre con numeros.
- Tests: `tests/test_annotate_step_numbering.py`.
- El panel de propiedades mide `PANEL_WIDTH` (370): con 290 el borde derecho salia cortado. Si una pagina nueva
  pide mas de 340 px hay que subirlo; se mide en la ventana real (las fuentes offscreen de las pruebas son otras).

## Valores de fabrica de la portada (2026-12-09)

- Titulo: contorno del texto encendido y opacidad de la banda al 70 % (`text_outline_enabled`, `band_opacity`).
- Subtitulo: contorno del texto y degradado del borde encendidos, y `subtitle_y = 875` (X automatica segun la
  posicion elegida; en un lienzo mas bajo la franja se acomoda dentro). Opacidad del fondo al 75 %.
- `presets/default.json` se regenero con esos valores. Un preset guardado antes conserva los suyos; si le falta un dato,
  toma el de fabrica. Las pruebas de dibujo parten del subtitulo liso de antes (`CoverConfig = partial(...)`) y las
  de valores de fabrica usan `_CoverConfig()`.
