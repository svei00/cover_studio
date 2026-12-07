"""Formatos del paso (1, A, a, I, i): escritura, series separadas, guardado y panel."""
from __future__ import annotations

import pytest
from PIL import Image
from PySide6.QtWidgets import QApplication

from core.annotate import style
from core.annotate.edit import duplicate_items, last_step_numbering, next_step_number
from core.annotate.io import item_from_dict, item_to_dict
from core.annotate.model import StepBadge, StepNumbering
from core.annotate.numbering import step_label
from core.annotate.primitives import step_primitives
from core.annotate.text_measure import measure_line
from ui.annotate.controller import Tool
from ui.annotate.tab import AnnotateTab


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def _step(item_id: str, number: int, numbering: StepNumbering = StepNumbering.NUMBER) -> StepBadge:
    return StepBadge(item_id, (100.0, 100.0), number, numbering=numbering)


def _text(step: StepBadge):
    return step_primitives(step, 1.0)[-1]


@pytest.mark.parametrize("number, numbering, label", [
    (3, StepNumbering.NUMBER, "3"),
    (1, StepNumbering.ORDINAL, "1º"), (12, StepNumbering.ORDINAL, "12º"),
    (1, StepNumbering.UPPER, "A"), (26, StepNumbering.UPPER, "Z"), (27, StepNumbering.UPPER, "AA"),
    (2, StepNumbering.LOWER, "b"), (28, StepNumbering.LOWER, "ab"),
    (4, StepNumbering.ROMAN, "IV"), (14, StepNumbering.ROMAN, "XIV"), (999, StepNumbering.ROMAN, "CMXCIX"),
    (9, StepNumbering.ROMAN_LOWER, "ix"),
    (0, StepNumbering.UPPER, "0"),
])
def test_escritura_del_paso(number, numbering, label):
    assert step_label(number, numbering) == label
    assert _text(_step("a1", number, numbering)).text == label


def test_un_romano_largo_se_encoge_para_caber():
    corto, largo = _text(_step("a1", 1, StepNumbering.ROMAN)), _text(_step("a2", 38, StepNumbering.ROMAN))   # XXXVIII
    assert corto.size == pytest.approx(style.STEP_RADIUS * style.STEP_NUMBER_RATIO)
    assert largo.size < corto.size
    assert measure_line(largo.text, 100.0, True) * largo.size / 100.0 <= style.STEP_RADIUS * style.STEP_LABEL_MAX_WIDTH + 1.0


def test_los_numeros_y_el_tamano_manual_no_se_tocan():
    assert _text(_step("a1", 100)).size == pytest.approx(style.STEP_RADIUS * style.STEP_NUMBER_RATIO)
    manual = StepBadge("a2", (0.0, 0.0), 38, number_size=24.0, numbering=StepNumbering.ROMAN)
    assert _text(manual).size == pytest.approx(24.0)


def test_cada_formato_cuenta_su_serie():
    items = [_step("a1", 1), _step("a2", 2), _step("a3", 1, StepNumbering.LOWER)]
    assert next_step_number(items) == 3
    assert next_step_number(items, StepNumbering.LOWER) == 2
    assert next_step_number(items, StepNumbering.ROMAN) == 1


def test_el_ultimo_paso_es_el_mas_reciente_aunque_este_debajo():
    items = [_step("a10", 1, StepNumbering.UPPER), _step("a2", 1)]
    assert last_step_numbering(items) is StepNumbering.UPPER
    assert last_step_numbering([]) is StepNumbering.NUMBER


def test_duplicar_continua_la_serie_del_original():
    items = [_step("a1", 1, StepNumbering.UPPER), _step("a2", 5)]
    copy, = duplicate_items(items, [items[0]], 16.0)
    assert (copy.numbering, copy.number) == (StepNumbering.UPPER, 2)


def test_el_proyecto_guarda_el_formato_y_los_viejos_abren_con_numeros():
    step = _step("a1", 3, StepNumbering.ROMAN)
    assert item_from_dict(item_to_dict(step)) == step
    old = item_to_dict(step)
    del old["numbering"]
    assert item_from_dict(old).numbering is StepNumbering.NUMBER
    assert item_from_dict({**old, "numbering": "griego"}).numbering is StepNumbering.NUMBER


def test_cambiar_el_formato_en_el_panel_y_seguir_la_serie(qapp, tmp_path):
    path = tmp_path / "captura.png"
    Image.new("RGB", (800, 500), "white").save(path)
    tab = AnnotateTab()
    tab.load_capture(path)
    tab.tool_buttons[Tool.STEP].click()
    tab.controller.press((100.0, 100.0), 4.0)
    tab.panel._step_numbering.setCurrentIndex(tab.panel._step_numbering.findData(StepNumbering.LOWER.value))
    tab.controller.press((200.0, 100.0), 4.0)
    assert [(s.number, s.numbering) for s in tab.doc.items] == [(1, StepNumbering.LOWER), (2, StepNumbering.LOWER)]
