"""cover_cli: JSON in, PNG out, sin Qt."""

from __future__ import annotations

import json

from PIL import Image

import cover_cli


def _spec(tmp_path, **extra):
    spec = {"out": str(tmp_path / "c.png"), "width": 640, "height": 360, "title": "Vencimiento\nen dias habiles",
            "transparent": True, "config": {"band_margin_left": 40, "band_margin_top": 60, "band_width": 400,
                                            "band_height": 120, "font_size": 40}}
    spec.update(extra)
    return spec


def test_transparent_cover_has_alpha_outside_and_band_inside(tmp_path):
    out = cover_cli.render(_spec(tmp_path))
    with Image.open(out) as im:
        im = im.convert("RGBA")
        assert im.size == (640, 360)
        assert im.getpixel((620, 340))[3] == 0                      # corner: nothing drawn
        r, g, b, a = im.getpixel((50, 70))                          # band corner: green, partly transparent
        assert g > r and 150 < a < 200


def test_photo_fills_the_background(tmp_path):
    photo = tmp_path / "bg.png"
    Image.new("RGB", (64, 36), "#102030").save(photo)
    out = cover_cli.render(_spec(tmp_path, photo=str(photo), transparent=False))
    with Image.open(out) as im:
        assert im.convert("RGBA").getpixel((620, 340)) == (0x10, 0x20, 0x30, 255)


def test_subtitle_and_extras_are_drawn(tmp_path):
    logo = tmp_path / "logo.png"
    Image.new("RGB", (40, 40), "#FF0000").save(logo)
    spec = _spec(tmp_path, subtitle="El plazo no empieza el dia que te notifican",
                 extras=[{"type": "image", "path": str(logo), "x": 500, "y": 20, "width": 40, "height": 40},
                         {"type": "text", "x": 40, "y": 40, "size": 20, "runs": [{"text": "A", "color": "#00FF00"}, {"text": "B", "color": "#FFFFFF"}]}])
    out = cover_cli.render(spec)
    with Image.open(out) as im:
        im = im.convert("RGBA")
        assert im.getpixel((520, 40))[:3] == (255, 0, 0)            # the logo
        assert any(im.getpixel((x, y))[3] for x in range(0, 640, 4) for y in range(250, 360, 4))   # the strip (bottom right by default)


def test_newline_fixes_the_title_lines(tmp_path):
    svg, *_ = cover_cli.build(_spec(tmp_path, title="Uno\nDos tres cuatro"))
    assert ">Uno<" in svg and ">Dos tres cuatro<" in svg


def test_main_reports_errors(tmp_path, capsys):
    spec_file = tmp_path / "s.json"
    spec_file.write_text(json.dumps(_spec(tmp_path, photo=str(tmp_path / "missing.png"), transparent=False)), encoding="utf-8")
    assert cover_cli.main([str(spec_file)]) == 1
    assert "No existe la foto" in capsys.readouterr().err
    assert cover_cli.main([]) == 2


def test_many_lines_shrink_to_fit_the_band_height(tmp_path):
    svg, *_ = cover_cli.build(_spec(tmp_path, title="Uno\nDos\nTres"))      # band 120 px high, font 40: 3 lines need 144
    size = float(svg.split('font-size="')[1].split('"')[0])
    assert 3 * 1.2 * size <= 120 - 24 + 0.01
