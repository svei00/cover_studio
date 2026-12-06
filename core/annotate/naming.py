"""Nombres de los archivos derivados de una captura. Logica pura, sin Qt.

Contrato (de el dependen el editor del blog y los videos de antes/despues): en la carpeta de un post, `<nombre>.<ext>` es el
"antes" (la captura sin tocar) y `<nombre>_anotada.png` es el "despues". El editor del blog prefiere la anotada si las dos existen."""

from __future__ import annotations

from pathlib import Path

ANNOTATED_SUFFIX = "_anotada"
BACKUP_SUFFIX = ".original"   # el respaldo que deja SOBRESCRIBIR (`<nombre>.original.png`): no es una captura aparte


def annotated_name(path: Path) -> Path:
    """La ruta de la copia anotada de `path`: misma carpeta y mismo nombre (acentos, espacios y mayusculas intactos) con
    `_anotada` y extension `.png`. Una captura que ya termina en `_anotada` no lo repite (da su propio nombre, en `.png`), y un
    respaldo `<nombre>.original.png` cuenta como `<nombre>`."""
    stem = path.stem
    if stem.lower().endswith(BACKUP_SUFFIX) and len(stem) > len(BACKUP_SUFFIX):
        stem = stem[: -len(BACKUP_SUFFIX)]
    if not stem.lower().endswith(ANNOTATED_SUFFIX):
        stem += ANNOTATED_SUFFIX
    return path.with_name(f"{stem}.png")
