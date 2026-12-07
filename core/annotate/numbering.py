"""Como se escribe el numero de un paso: 1, 1º, A, a, I o i. El paso guarda siempre un entero; esto es solo su escritura."""
from __future__ import annotations

from core.annotate.model import StepNumbering

_ROMAN = ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
          (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"))


def _letters(number: int) -> str:
    """Como las columnas de Excel: A ... Z, AA, AB ..."""
    text = ""
    while number > 0:
        number, rest = divmod(number - 1, 26)
        text = chr(ord("A") + rest) + text
    return text


def _roman(number: int) -> str:
    text = ""
    for value, symbol in _ROMAN:
        times, number = divmod(number, value)
        text += symbol * times
    return text


def step_label(number: int, numbering: StepNumbering) -> str:
    """Texto del paso. Sin escritura para el cero o un negativo (proyecto editado a mano): se deja el numero."""
    if numbering is StepNumbering.NUMBER or number < 1:
        return str(number)
    if numbering is StepNumbering.ORDINAL:
        return f"{number}º"
    text = _letters(number) if numbering in (StepNumbering.UPPER, StepNumbering.LOWER) else _roman(number)
    return text.lower() if numbering in (StepNumbering.LOWER, StepNumbering.ROMAN_LOWER) else text
