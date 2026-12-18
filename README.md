# Cover Studio

GUI de escritorio (PySide6) para generar portadas 16:9 de Excel Solutions:
una foto de fondo con una banda de color, un titulo y un acento en "L" que
la abraza.

## Instalacion

Requiere Python 3.11+ (probado con 3.14). Windows es el entorno principal.

```bash
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

## Uso

```bash
.venv\Scripts\python main.py
```

1. Escribe el titulo y arrastra (o busca con "Examinar...") la foto de fondo. Si quieres, escribe
   tambien un **subtitulo**: una franja redondeada abajo (derecha, izquierda o centro) que se ajusta
   al texto y se configura en el grupo "Subtitulo" (color del texto, color y opacidad del fondo,
   color y grosor del borde, tamano de letra). La opacidad es solo del relleno; el texto y el borde
   van al 100 %, y con grosor 0 no hay borde. Vacio = no se dibuja nada.
2. Ajusta colores, geometria, tipografia y lienzo en el panel izquierdo. La
   vista previa de la derecha se actualiza sola medio segundo despues de
   cada cambio.
3. Arrastra la banda verde directamente en la vista previa para
   reposicionarla, o usa los sliders de margen para coordenadas exactas.
4. Click en **Generar**. La ruta de salida se autocompleta como
   `<carpeta-de-la-foto>/<slug-del-titulo>-cover.png`, editable.
5. Guarda combinaciones de diseno como preset desde la barra superior;
   `default.json` trae los valores de marca.

Si la ruta de salida coincide con la de la foto original, la app exige
escribir `SOBRESCRIBIR` para confirmar y guarda automaticamente una copia
`<archivo>.original.png` antes de sobrescribir.

## Pestaña "Anotar"

Anota capturas de pantalla con la identidad visual de Excel Solutions.

1. Abre una captura (**Abrir...**, arrastrándola a la ventana, o pegándola con `CTRL + V`;
   las pegadas se guardan en la carpeta Imágenes, subcarpeta Cover Studio).
2. Elige una herramienta y dibuja sobre la captura: **Marco con flecha** (marco con
   resplandor dorado y flecha), **Flecha**, **Paso** (círculo numerado: 1, 1º, A, a, I o i, en «Formato»), **Texto**
   (etiqueta con estilos Nota, Nota 2 post-it, Exito, Alerta, Alerta 2 roja y Libre; con color de letra
   y opacidad), **Pixelar** (para anonimizar RFC, nombres, UUID)
   y **Lupa** (amplía una zona en un lente aparte: circular, ovalada, o rectangular con
   esquinas ajustables). Hay **Marco con flecha** y **Marco** (sin flecha); en la flecha de
   su botón o en «Forma» del panel se elige rectángulo, círculo u óvalo dibujado a mano.
   La flecha que se agrega a un Marco sin flecha usa el diseño dinámico.
3. **Seleccionar** mueve y redimensiona; `Suprimir` borra; `CTRL + Z` / `CTRL + Y`
   deshacen y rehacen. El panel de la derecha edita las propiedades de lo seleccionado
   y, sin selección, el margen extra y la escala de trazo del documento.
4. **Exportar PNG...** (y SVG opcional) o **Copiar** al portapapeles. Nunca sobrescribe
   la captura original salvo que escribas `SOBRESCRIBIR`, y entonces la respalda como
   `<nombre>.original.png`.
5. **Guardar proyecto** (`CTRL + S`) deja un `.anotar.json` junto a la captura; al
   volver a abrirla se recuperan las anotaciones.
6. **Guardar copia anotada** (`CTRL + SHIFT + S`) escribe `<nombre>_anotada.png` junto a la
   captura, sin preguntar, y guarda también el proyecto (ver abajo el contrato de nombres).
7. **Duplicar** (`CTRL + D` o clic derecho) copia lo seleccionado, con sus cambios, un poco
   corrido. `TAB` en los cuadros de texto pasa al siguiente campo.

### Contrato de nombres: antes y después

El editor del blog y los videos de antes/después dependen de estos nombres:

| Archivo | Qué es |
|---|---|
| `<nombre>.<ext>` | "antes": la captura original, nunca se modifica al guardar la copia |
| `<nombre>_anotada.png` | "después": la copia anotada; si ya existe se reemplaza |
| `<nombre>.anotar.json` | las anotaciones, para volver a editar el original |

- El nombre se conserva tal cual (acentos, espacios, mayúsculas). No se repite el sufijo
  (`_anotada_anotada`), y un respaldo `<nombre>.original.png` cuenta como `<nombre>`.
- Si abres la propia `_anotada`, no se sobrescribe: abre el original.
- Una captura pegada con `CTRL + V` no tiene carpeta de post: la primera vez eliges dónde
  guardar su copia, y se recuerda la última carpeta.
- **Exportar PNG...** no cambió: su nombre sugerido es `<nombre>-anotada.png` (con guion) y el
  editor del blog NO lo toma como copia anotada.
- La portada de la pestaña Portada sigue siendo `<titulo>-cover.png`.

**Colores:** por defecto son los de marca. Sin selección, el panel tiene la paleta del
documento (recuadro, flecha, resplandor, marco de la lupa, paso numerado) y
"Restaurar colores de marca"; cada anotación puede además tener un color propio y volver
a la paleta con el botón "Paleta". La paleta se guarda en el proyecto.

El pixelado se aplica antes que todo lo demás: un dato tapado no reaparece dentro de una
lupa ni en el SVG exportado. El diseño completo está en `docs/arquitectura-anotar.md`.

## Estructura

```
core/       logica pura (SVG, texto, presets) — sin Qt, testeable por separado
ui/         ventana, widgets reutilizables y panel de vista previa
presets/    presets guardados en JSON
tests/      pytest para core/
```

## Tests

```bash
.venv\Scripts\python -m pytest tests/ -v
```

## Notas tecnicas

- El SVG se rasteriza con `resvg_py` (bindings de Rust, sin dependencias
  nativas). No usa `cairosvg`: en Windows requiere instalar por separado el
  runtime de GTK para obtener `libcairo-2.dll`, algo que `resvg_py` evita
  por completo.
- El acento en "L" se deriva de un solo calculo con signos segun la
  orientacion (`compute_accent_path` en `core/geometry.py`), no de cuatro
  bloques copiados — asi las cuatro orientaciones quedan geometricamente
  consistentes y las esquinas redondeadas cierran bien en cualquier radio.
