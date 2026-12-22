# Traspaso para la siguiente sesion

Leelo completo antes de tocar codigo. Lo escribio la sesion anterior para que esta pueda empezar
sin repetir descubrimientos ni preguntar lo que ya se decidio. (Reescrito el 2026-10-18: el traspaso
anterior estaba desactualizado; todo su backlog esta HECHO.)

## 0. Nota de cambios aprobados por el usuario (2026-12-18)

El usuario reviso y **aprueba** los cambios de esta etapa; el documento de arquitectura (`docs/arquitectura-anotar.md`) se mantiene
sincronizado con ellas:

- **Home / Ctrl+Home** en Titulo y Subtitulo de Portada: `HomeToStartFilter` (`ui/widgets.py`, conectado en `ui/main_window.py`);
  test `tests/test_portada_home_key.py` (commit `4dd596c`).
- **Marcador**: formas rectangulo, circulo y ovalo a mano (`MarkerShape`, helpers en `primitives.py`, hit-test de elipse en `edit.py`,
  JSON y panel); botones renombrados "Marco con flecha" y "Marco"; la flecha del marcador es la dinamica. Tests:
  `tests/test_annotate_marker_shapes.py` y `tests/test_annotate_interaction.py`.
- **Lupa nueva**: conector `#621132` (`RED`), trazado Con codo (`ConnectorRoute.ELBOW`), resplandor del lente y del conector encendidos;
  "Conector > Color" restablece a `#621132` y "Trazado" a Con codo. Los valores del modelo/JSON viejo siguen igual (compatibilidad).
- **Flecha Z**: el asa azul del medio (`Handle.MID`) se arrastra a lo largo del recorrido y ahora tambien puede pasar del inicio o del
  final (`elbow_split` en -1..2): la Z invierte la direccion de su escalon en vez de degenerar en L; el spin "Tramo del medio" va de
  -100 a 200 % (Flecha y Marcador). Tests: `tests/test_annotate_arrow_elbow.py`.
- **Emoji**: el selector vive en un `EmojiPickerDialog` flotante no modal (ya no en un QMenu, que se cerraba con Win + .); el cuadro
  inserta/aplica el emoji en cuanto aparece, sin Enter. Tests: `tests/test_annotate_emoji.py`.
- **Llave**: las llaves nuevas nacen con el pico al lado opuesto (`flip=True`, tambien el "Invertir lado" del panel), texto del pico
  con estilo "Alerta" (`alerta2`) y opacidad 80 % editable en el panel ("Opacidad del texto"). JSON guarda `label_opacity`; un
  proyecto viejo sin la clave abre al 100 % y con su `flip`/estilo guardados.
- **Texto**: el estilo por defecto es "Alerta" (`alerta2`, fondo `#D32F2F`); los nombres del combo se intercambiaron ("Alerta" =
  `alerta2`, "Alerta 2" = `alerta`); opacidad por defecto 80 % (restablecer vuelve a 80 %). Los proyectos viejos conservan su
  opacidad guardada; sin la clave abren al 100 %.
- **Emoji en espejo y ovalo a mano (segunda tanda del 2026-12-18, aprobada)**: `Emoji.flip` + asa azul `Handle.FLIP` (arrastrarla al otro
  lado del centro invierte, como la Llave) + casilla "Invertir (espejo horizontal)" en el panel; JSON `flip`. El ovalo a mano es ahora
  una brochada rellena de vuelta y media (2026-12-21, `core/annotate/brush_oval.py`; el pintor de Qt usa `Qt.WindingFill`). Hay ademas ovalo regular, giro
  de ambos ovalos con asa azul y espejo de la brochada (2026-12-22). El selector de emojis espera a que termine de llegar un emoji
  compuesto (`SETTLE_MS` en `emoji_picker.py`). Las banderas salen como letras porque la fuente de Windows no las trae. Tests:
  `tests/test_annotate_emoji.py`, `tests/test_annotate_marker_shapes.py`.

## 1. Que hay (estado al cerrar la sesion anterior)

Cover Studio: app de escritorio PySide6 en `D:\repos\cover_studio` (Windows, Python 3.14, venv en
`.venv`). Se abre con `run_cover_studio.bat` o `.vbs`. **1708 tests pasan.** Ultimo commit al escribir esto: `ed7d41a` (la sesion WEB, autor "Claude", 28-oct: asa del tramo
medio de la flecha en Z); antes `0a0387f` y `03a0818` (codo L/Z y edicion de varias a la vez), `ea95a43` (lienzo en blanco),
`2916375` (menu de clic derecho), `77736a0` (pegar encima), `01951c6` (Escalar + colores de marca). La sombra en el margen extra
(seccion 3.1f) esta hecha y SIN commitear al escribir esto.

- **Pestana "Portada"**: genera portadas 16:9 (foto + banda + titulo + acento en L), vista previa en
  vivo con hilo y debounce, arrastre de la banda y del subtitulo, presets, guarda anti-sobrescritura.
  Subtitulo con degradado de relleno y de borde (dos colores), contorno de letras y posicion en pixeles.
  **Boton "Nueva portada"** (Ctrl+N, barra de arriba): `MainWindow.new_cover()` limpia titulo, subtitulo, foto, ruta de
  salida (y `output_manually_edited`, que si no frenaba el autorrelleno), `last_output_path`, el aviso de que no cabe y la
  vista previa (`PreviewWidget.clear_preview()` descarta tambien el render en curso). CONSERVA el diseno. Pregunta antes de
  descartar solo si hay contenido distinto de lo ultimo generado (`_cover_signature`). Tests: `tests/test_main_window_new_cover.py`.
  Nota de pruebas: `QTest.qWait` retiene el GIL y hace que el hilo de la vista previa tarde segundos; con `app.exec()` real tarda 0,5 s.
- **Pestana "Anotar"**: anota capturas con la identidad de Excel Solutions. Herramientas: Seleccionar,
  Marcador (con flecha), Recuadro, Resaltar, Flecha y Linea (puntas, estilos, **codo en L o en Z** con asa para el tramo medio), **Lapiz** y
  **Resaltador libre** (mano alzada, suavizado), Paso, Texto, Pixelar, **Foco**, Lupa (rectangular por
  defecto; circular, ovalada o con esquinas; marco, conector y resplandor), Recortar (no destructivo).
  Check/Cruz/Icono (iconos vectoriales). Todas se repiten sin volver a pulsar el boton MENOS Texto, Seleccionar, Recortar y Foco
  (`STICKY_TOOLS`). **Seleccion multiple** (Ctrl/Shift + clic, rectangulo, Ctrl+A): alinear (contra la seleccion o la imagen),
  distribuir, mover en grupo y **editar el formato de varias del mismo tipo a la vez** (`controller.edit_target()`).
  **Pegar encima** (Ctrl+Shift+V / boton): imagen del portapapeles sobre la captura, movible y redimensionable sin deformar, con
  sombra flotante, esquinas y borde; **menu de clic derecho** y **orden de capas** (Traer al frente...); **Lienzo en blanco**.
  Paleta del documento + color propio por anotacion, margen extra, escala de trazo, deshacer/rehacer,
  restablecer al valor por defecto (doble clic en la etiqueta o boton), zoom/desplazamiento, guardar
  proyecto (`.anotar.json`), copiar, exportar PNG/SVG, aviso de cambios sin guardar.
- **Boton "Escalar"** (Anotar): agranda la captura ORIGINAL 2x/3x/4x (Lanczos + nitidez) y la guarda como
  `nombre@2x.png` aparte, sin tocar el documento abierto. Es solo remuestreo: no inventa detalle (Lightshot y
  la captura de Windows del usuario tienen la MISMA resolucion). La fase 2 con IA (Real-ESRGAN) NO esta hecha y
  no se recomienda para capturas con cifras (puede deformar digitos).
- **Colores de marca configurables**: `brand.json` en la carpeta de usuario (`%APPDATA%\Cover Studio`)
  alimenta los valores POR DEFECTO de Portada y de los documentos nuevos de Anotar. Boton "Editar colores de
  marca..." en las dos pestanas. Sin archivo = Excel Solutions identico a lo de siempre. NO cambia proyectos
  ya guardados ni presets.
- **Animaciones**: SOLO la fase 0 (`core/easing.py`, `core/text_metrics.py`). Fases 1 a 7 pendientes.

Mapa de modulos nuevos de esta etapa (todo con tests en `tests/`):
- `core/annotate/freehand.py` (lapiz: decimar -> suavizar Chaikin -> Ramer-Douglas-Peucker; curva Catmull-Rom
  compartida por Qt y SVG via `PPolyline`).
- `core/annotate/raster.py` (`apply_redactions`, `apply_spotlight`, `lens_crops`; orden del pipeline:
  captura -> IMAGENES PEGADAS -> pixelado -> recortes de lupa -> foco -> anotaciones; `overlay_frame` arma el marco del margen).
- `core/annotate/overlay.py` (imagen pegada: tamano inicial, sombra), `layers.py` (orden), `blank.py` (lienzo en blanco), `align.py`,
  `icons.py`; `ui/annotate/context_menu.py`, `blank_dialog.py`.
- `core/annotate/upscale.py`, `core/brand.py`, `core/user_settings.py` (colores personalizados + escritura
  atomica `write_text_atomic`), `ui/brand_dialog.py`.

Documentos de diseno (fuente de verdad, leelos segun la tarea):
- `docs/arquitectura-anotar.md` — como esta hecha la pestana Anotar y por que (una seccion por funcion).
- `docs/arquitectura-animacion.md` — diseno de las animaciones (video/GIF), con firmas y criterios.

Al empezar: corre `git status` y `git log --oneline -5`, y la suite completa.

## 2. Como trabajar con este usuario

- Habla espanol. Directo, sin rodeos; reporta con honestidad lo que NO pudo probar y lo que encontraste
  mal (varias veces se encontraron fallos propios midiendo: un rendimiento de 54 s, una regresion de ancho
  de ventana, pruebas debiles).
- **Fases chicas y revisables.** Su limite semanal es real: no lances subagentes caros sin avisar.
  Prefiere Opus para arquitectura y Sonnet para ejecutar.
- **Hay una sesion WEB (Claude Code en la web) que tambien commitea sola** (autor "Claude", sin pedirlo; p. ej. `03a0818`..`ed7d41a`). Antes de
  trabajar, `git log --format='%h %an %s' -10` para ver si hay commits que no conoces y lee lo que documentaron; si el remoto avanzo mientras
  tienes commits locales sin subir, hay que integrar (`git pull --rebase`) antes de empujar.
- **Todo va a `main`, pero los commits los hace el usuario** (corregido el 2026-12-06): no commitees ni empujes salvo que lo pida
  en ese momento. Deja los cambios sin commit en `D:\repos\cover_studio` (su app corre desde ahi; si la sesion arranca en un
  worktree, dilo y pasalos al final) y dale los comandos. Mensaje corto en texto plano, sin Co-Authored-By.
- Verifica con tests Y mirando el resultado en la ventana REAL (ver trampas). Si algo se puede medir, mide.
- No repitas lo ya decidido ni vuelvas a ofrecer opciones que descarto.

## 3. Pendiente: lo que el usuario pidio y aun NO esta hecho

### 3.1 Intensidad y grosor del Resplandor: HECHO
Ver `docs/arquitectura-anotar.md` ("Resplandor ajustable"). Campos `glow_strength`/`glow_size` en las 5 anotaciones con
resplandor, helper `style.glow_rings`, filas en el panel. Tests: `tests/test_annotate_glow_tuning.py` y `_ui.py`.
Verificado a ojo sobre fondo claro y oscuro.

### 3.1b Conector de la lupa movible: HECHO
Ver `docs/arquitectura-anotar.md` ("Conector de la lupa"). Tests: `tests/test_annotate_lens_connector_edit.py`.
El CODO en angulo recto tambien esta hecho (`connector_route`, `PPath`; `tests/test_annotate_lens_connector_elbow.py`).

### 3.1c Iconos vectoriales (check, cruz, alerta, info, pregunta, estrella, mas, menos): HECHO (fase A)
Ver `docs/arquitectura-anotar.md` ("Iconos vectoriales"). Botones Check / Cruz / Icono(menu). Tests: `test_annotate_icons.py`,
`test_annotate_icons_ui.py`. **Fase B HECHA el 2026-12-05 (ver `docs/arquitectura-anotar.md`, "Emoji como sello"); lo que sigue describe el plan original:** emojis de Windows como stickers (boton que abre
Win+. o selector propio; Qt rasteriza el glifo a color con Segoe UI Emoji; se incrusta como imagen; el proyecto guarda el
caracter). Antes de prometerla, MEDIR que Qt los dibuje a color con ese metodo (hoy Texto los pinta monocromos en pantalla).

### 3.1d Seleccion multiple + alinear y distribuir: HECHO
Ver `docs/arquitectura-anotar.md` ("Seleccion multiple, alinear y distribuir"). Tests: `test_annotate_multiselect.py`,
`test_annotate_align.py`. **`selected_item()` es None con 2+ seleccionadas**: todo lo que edita propiedades es de una sola.

### 3.1d-bis Editar formato de varias a la vez + codo en flechas/lineas: HECHO (lo hizo la sesion web)
Ver `docs/arquitectura-anotar.md` ("Cambiar el formato de varias a la vez" y "Flecha y linea con codo"). Tests: `test_annotate_multiedit.py`,
`test_annotate_arrow_elbow.py`. **Ojo: `selected_item()` sigue siendo None con 2+; lo que edita propiedades usa `controller.edit_target()`.**
"Distribuir" paso a la barra compartida de alinear. La Z (dos esquinas) tambien esta hecha. El tramo del medio de la Z tiene asa en el lienzo. La flecha del Marcador ya lleva codo L/Z y curva (2026-12-05).

### 3.1e Pegar encima (Ctrl+Shift+V) + menu de clic derecho + lienzo en blanco: LAS TRES FASES HECHAS
Ver `docs/arquitectura-anotar.md` ("Pegar encima", "Menu de clic derecho y orden de las capas" y "Lienzo en blanco"). Tests:
`test_annotate_overlay.py`, `test_annotate_overlay_ui.py`, `test_annotate_layers.py`, `test_annotate_blank.py`. Fases 1 y 2
commiteadas (`77736a0`, `2916375`, `ea95a43`).
**Pendiente / ideas (no pedidas):**
- Atajos para el orden (Ctrl+] / Ctrl+[), menu en un hueco (Pegar encima), fondo transparente del lienzo, cambiar tamano o color de un
  lienzo ya creado.
- Fase B de iconos (emojis como stickers) puede reutilizar `ImageOverlay`.
- **Trampas de pruebas**: un `QMenu.exec` o un dialogo modal real cuelga pytest y `monkeypatch` sobre `QMenu.exec` no lo intercepta; usa
  los puntos `AnnotateCanvas._exec_menu`, `AnnotateTab._ask_discard` y `AnnotateTab._ask_blank_canvas` (conftest los anula). Agregar un
  boton a la fila de herramientas cambia cuantas filas ocupa, el zoom de ajuste y, con el, redondeos de flotantes en pruebas que comparen
  coordenadas con `==`: usa `pytest.approx`.

### 3.1f Sombra de la imagen pegada en el margen extra: HECHO (sin commitear al escribir esto)
Ver `docs/arquitectura-anotar.md` ("Pegar encima: marco del margen extra"). Tests: `tests/test_annotate_overlay_frame.py`. Con "Margen
extra" la sombra y lo que cuelga de una imagen pegada se ven (pantalla y exportacion); sin margen se recortan en el borde como antes.

### 3.1g Flecha dinamica (estilo ShareX) + familia "llave": HECHAS LAS DOS FASES
El usuario quiere la flecha mas dinamica, como la de ShareX (y no la fina de Lightshot), y una herramienta de llave que aproveche el mismo
diseno. **Marco los 4 rasgos de la flecha y 3 extras de la llave.** Hoy `Arrow` = linea de grosor parejo + punta triangular rellena o punto,
rayas, resplandor y codo L/Z (`route`, `elbow_z`, `elbow_split`). No se vio una captura de la flecha de ShareX: si el usuario la pasa, copiarla.

**A. Flecha dinamica: HECHA (2026-11-05, sin commitear al escribir esto; ver `docs/arquitectura-anotar.md`, "Flecha dinamica")** (campos NUEVOS con valor por defecto = la flecha de hoy; los proyectos viejos abren identicos). Lo de abajo es el diseno original:
- **Conica**: cuerpo que va de delgado en la cola a grueso cerca de la punta (poligono relleno `PPolygon` por el camino, sin raya).
- **Curva**: nueva ruta `ConnectorRoute.CURVE` (Bezier cuadratica con un punto de control; asa en el medio del lienzo como el asa de la Z).
  Excluyente con el codo (la ruta es una sola). Tolerancia de seleccion por distancia a la curva aplanada.
- **Punta grande y solida**: tamano de punta propio (`head_size`, multiplicador) que escala con el grosor.
- **Sombra suave**: `shadow` + intensidad, distinta del resplandor; capas apiladas desplazadas hacia abajo (igual que `glow_rings`, para que Qt y
  SVG coincidan sin filtros). Cuenta para `item_box`/`required_padding`.
- Propuesta: nuevo campo de estilo (clasica / dinamica); la herramienta Flecha crea por defecto la DINAMICA y Linea y la flecha del Marcador
  se quedan como estan. Confirmar con el usuario si prefiere otro default.

**B. Llave y familia: HECHA (2026-10-23, sin commitear al escribir esto; ver `docs/arquitectura-anotar.md`, "Llave, corchete, parentesis y cota")**.
Una sola herramienta "Llave" (`Bracket`, `BracketKind` = llave, corchete, parentesis, cota) con pico a `depth` px hacia un lado (`flip`) y asa
en el pico; contenido del pico `TipContent` = NADA / TEXTO (textos rapidos Total, Error, Paso 1... o propio, con estilo y tamano) / ICONO (el
"spot" libre); en la cota un texto vacio muestra su medida. Pendiente de esta familia (no pedido): color propio del texto del pico, rayas en el
trazo, otros contenidos del pico (sticker, imagen).

### 3.2 Otros (no pedidos; solo si el usuario los retoma)
- Escalado fase 2 (IA, Real-ESRGAN ncnn externo): no recomendado; ver arriba.
- Que un Paso nuevo herede el estilo del ultimo Paso; asas de tamano en el lienzo para el Paso.
- La marca no cubre tipografia ni algunos colores internos (presets de texto de Anotar, resaltador rapido): se
  agregarian como colores con nombre en `core/brand.py::Brand`.
- El color de marca del lapiz/flecha/recuadro (`#621132`, vino) casi no se ve sobre capturas OSCURAS: se cambia
  el color del trazo o se ajusta la marca.

## 4. Trampas tecnicas (cada una costo tiempo)

- **Herramienta Bash**: los heredocs con comillas triples simples o con ciertos caracteres hacen que el analizador
  del comando falle ("unexpected EOF"), y los escapes `\n` dentro de un heredoc de Python se convierten en
  saltos de linea reales. Escribe los scripts de parche con la herramienta Write en el scratchpad y ejecutalos.
  Los parches usan una funcion `patch(path, pairs)` que verifica `count == 1` y solo escribe si TODOS los
  reemplazos coinciden (si falla, no deja cambios a medias). Escribe siempre con `encoding="utf-8"`.
- **`QT_QPA_PLATFORM=offscreen` en Windows no tiene fuentes**: el texto sale como cuadritos. Para MIRAR la
  interfaz, renderiza con la plataforma real y usa `widget.grab()`; los tests si usan offscreen.
  **Los scripts visuales deben poner `COVER_STUDIO_HOME` a una carpeta temporal** (si no, escribirian el
  `brand.json` y los colores personalizados REALES del usuario). `tests/conftest.py` ya lo hace para los tests.
- **Un dialogo modal cuelga pytest.** `tests/conftest.py` parchea `AnnotateTab._ask_discard`. Corre siempre
  `timeout 118 ./.venv/Scripts/python.exe -m pytest tests -q`. En pruebas de dialogos, parchea `exec`.
- **La barra superior de Anotar esta AL LIMITE de ancho** (minimo de la pestana ~1264 px; pantallas de 1366 px).
  Agregar un boton la ensancho a 1408 y rompio un test de zoom y las ventanas chicas; la solucion fue que la
  etiqueta de informacion ceda (`QSizePolicy.Ignored`). Hay un test (`test_la_barra_superior_no_obliga...`).
- **La pantalla debe mostrar lo que se exporta**: el lienzo recorta lo dibujado al area exportada (imagen + margen).
- **Una sola geometria para pantalla y SVG**: `primitives.py` alimenta a Qt (`painter.py`) y a resvg (`svg.py`);
  cualquier primitiva nueva necesita pintor Qt, SVG, `bounds.py` y un test de paridad de pixeles.
- **Rendimiento**: mide las rutas con entradas patologicas (un trazo de 20000 puntos en zigzag tardaba 54 s antes de
  `decimate`).
- **Qt degrada los enums `str, Enum`** a `str` al pasar por `currentData()`: envuelve con `Enum(...)`.
- **Parametros que chocan con campos**: por eso el flag de `edit_selected` es `_merge`.
- **Granularidad del deshacer**: una decision = un paso (un trazo, un cambio de modo, reemplazar el foco = un paso;
  macro `beginMacro/endMacro` cuando hay varios comandos).
- **Lambdas conectadas a senales** de un objeto que se destruye imprimen tracebacks; usa metodos enlazados.
- **`self.config` en `_apply_config_to_widgets`** (Portada): se asigna AL FINAL. `font_family` de la ventana depende
  de las fuentes instaladas: no compares un `CoverConfig` completo, compara los campos de color.
- `resvg_py` no libera el GIL; no usar `cairosvg`. Pillow sin `raqm` no hace kerning.
- Las anotaciones nuevas tocan SIEMPRE los mismos sitios: `core/annotate/model.py` (dataclass + union), `style.py`
  (constantes), `primitives.py`, `bounds.py`, `svg.py`, `painter.py`, `io.py` (serializar con `.get(...)` y
  recortes de rango para que proyectos viejos abran), `edit.py` (hit-test/asas/mover/redimensionar),
  `ui/annotate/controller.py` (herramienta), `panel.py` (pagina de propiedades, indice `_PAGE_*` + rama en `sync`),
  `tab.py` (boton) y sus tests. Las del bitmap (pixelado, foco) ademas tocan `raster.py` y el pipeline de
  `tab.refresh` / `svg.build_svg`.
- **Atajos de Anotar (Ctrl+V/C/Z/Y/S/0/1/+/-)**: son `Qt.WindowShortcut`, NO `WidgetWithChildrenShortcut`. Con el segundo, al cambiar de
  pestana con el mouse el foco se queda en la `QTabBar` (fuera de la pestana) y Ctrl+V no hacia nada (bug reportado el 2026-10-22).
  Qt solo activa un atajo de ventana mientras su widget esta visible, asi que no choca con la pestana Portada; los cuadros de texto
  aceptan Copiar/Pegar/Deshacer por su cuenta (`ShortcutOverride`). Prueba: `tests/test_annotate_shortcuts.py`.
  `QTest.keyClick(w, ...)` manda la tecla a `w`, no al widget con foco: para probar un cuadro de texto apunta al cuadro.
- Git en Windows avisa "LF will be replaced by CRLF": es solo un aviso.

## 5. Pendiente aparte (no mezclar con lo anterior)

**Animaciones, fases 1 a 7** — ver `docs/arquitectura-animacion.md` (tiene firmas, criterios de
aceptacion y riesgos). La siguiente es la fase 1: refactor de `build_svg` que debe dejar el PNG
byte-identico. El usuario decide cuando; no la empieces sin preguntar.

## 6. Prompt para pegar al iniciar la sesion

> Continuamos Cover Studio en `D:\repos\cover_studio`. Lee primero `docs/siguiente-sesion.md` (estado,
> preferencias, trampas y pendiente) y luego la seccion relevante de `docs/arquitectura-anotar.md`. Corre
> `git status`, `git log --oneline -8` y la suite de tests. Lo ultimo fue la seccion 3.1g (flecha dinamica y familia de llave): HECHO. Pregunta
> que sigue; confirma conmigo lo que este marcado como pendiente, dime tu plan en pocas lineas y espera mi
> visto bueno antes de escribir codigo. Trabaja en fases chicas, con tests y verificacion visual en la ventana
> real, y dame los comandos de commit (sin Co-Authored-By); despues de que commitee, verifica con git.
