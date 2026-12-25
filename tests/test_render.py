import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "render" / "image"))
sys.path.insert(0, str(ROOT / "sim"))
import render as image_render  # noqa: E402
import tank  # noqa: E402

CARDS = {
    "code": {"layout": "code", "headline": "Same value, different object",
             "code": ["Integer a = 127, b = 127;", "> a == b   // true"], "lesson": "Use equals() for objects."},
    "stat": {"layout": "stat", "headline": "One number hides the other",
             "stat": {"value": "0.62", "label": "recall", "note": "8 of 13 caught"}, "lesson": "Report both."},
    "table": {"layout": "table", "headline": "VPN or Direct Connect",
              "rows": [["VPN", "hours to set up, runs over the internet"], ["Direct Connect", "weeks to provision"]]},
}


def folder_with(tmp_path, card):
    meta = {"date": "2026-11-16", "series": "dsa-in-java", "part": 2, "title": "T", "card": card}
    (tmp_path / "post.md").write_text("---\n" + yaml.safe_dump(meta) + "---\n\n## linkedin\n\ntext\n")
    return tmp_path


@pytest.mark.parametrize("layout", sorted(CARDS))
def test_each_layout_renders_a_1200_square(tmp_path, layout):
    out = image_render.render(folder_with(tmp_path, CARDS[layout]))
    assert Image.open(out).size == (1200, 1200)


def test_every_theme_of_the_selected_option_renders(tmp_path):
    folder = folder_with(tmp_path, CARDS["code"])
    opt = image_render.brand.CFG["options"][image_render.brand.CFG["selected"]]
    for theme in opt["themes"]:
        assert Image.open(image_render.render(folder, theme)).size == (1200, 1200)


def test_text_that_cannot_fit_is_an_error_not_a_clipped_image(tmp_path):
    card = {**CARDS["code"], "code": ["x" * 200]}
    with pytest.raises(ValueError):
        image_render.render(folder_with(tmp_path, card))


def test_stat_label_is_measured_as_drawn_and_raises_when_too_long(tmp_path):
    def card(label):
        return {**CARDS["stat"], "stat": {"value": "0.62", "label": label}}

    # 41 characters fill the panel at 32 px with letter spacing 3; without the spacing 48 would pass.
    image_render.render(folder_with(tmp_path, card("x" * 41)))
    (tmp_path / "image.png").unlink()
    for n in (42, 48, 80):
        with pytest.raises(ValueError, match="stat label does not fit"):
            image_render.render(folder_with(tmp_path, card("x" * n)))
    assert not (tmp_path / "image.png").exists()


def _stat_text_boxes(tmp_path, monkeypatch, note):
    """Top and bottom in px of each drawn line of the note and the lesson, on the fullest stat card."""
    drawn = []
    real_text = image_render.brand.Canvas.text

    def spy(self, xy, s, fnt, *args, **kwargs):
        box = fnt.getbbox(s, anchor="lm")
        drawn.append((s, xy[1] + box[1] / image_render.SS, xy[1] + box[3] / image_render.SS))
        return real_text(self, xy, s, fnt, *args, **kwargs)

    monkeypatch.setattr(image_render.brand.Canvas, "text", spy)
    lesson = "Report both numbers, because each of the two hides a mistake that the other one shows."
    card = {"layout": "stat", "headline": "80% precision, and 5 bad answers still got through",
            "stat": {"value": "0.62", "label": "recall", "note": note}, "lesson": lesson}
    image_render.render(folder_with(tmp_path, card))
    return [[d for d in drawn if len(d[0]) > 4 and d[0] in text] for text in (note, lesson)]


@pytest.mark.parametrize("note, lines", [
    ("8 of 13 bad answers caught", 1),
    ("Toy example: 13 bad answers, 10 flagged by the gate, 8 flagged correctly, and 5 that still went through.", 2),
])
def test_stat_note_ends_above_the_lesson(tmp_path, monkeypatch, note, lines):
    note_boxes, lesson_boxes = _stat_text_boxes(tmp_path, monkeypatch, note)
    assert (len(note_boxes), len(lesson_boxes)) == (lines, 2)
    assert lesson_boxes[0][1] - note_boxes[-1][2] >= 10


def test_stat_card_without_room_for_the_box_raises(tmp_path, monkeypatch):
    # The size limits of headline, note and lesson keep the box above the minimum, so use a shorter card.
    monkeypatch.setattr(image_render, "H", 1100)
    with pytest.raises(ValueError, match="stat card does not fit"):
        _stat_text_boxes(tmp_path, monkeypatch, "Toy example: 13 bad answers, 10 flagged by the gate, 8 flagged "
                                                "correctly, and 5 that still went through.")
    assert not (tmp_path / "image.png").exists()


def test_unknown_theme_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        image_render.render(folder_with(tmp_path, CARDS["code"]), "neon")


@pytest.mark.skipif(not (ROOT / "render/short/node_modules/yaml").exists() or not shutil.which("node"),
                    reason="render/short dependencies are not installed")
def test_srt_is_written_from_short_json(tmp_path):
    (tmp_path / "short.json").write_text(
        '{"title":"t","kicker":"k","scenes":[{"type":"title","text":"a","say":"First line.","seconds":20},'
        '{"type":"outro","say":"Last line.","seconds":15}]}')
    subprocess.run(["node", str(ROOT / "render/short/render.mjs"), str(tmp_path), "--srt-only"], check=True)
    srt = (tmp_path / "short.srt").read_text()
    assert "00:00:00,000 --> 00:00:19,950\nFirst line." in srt
    assert "00:00:20,000 --> 00:00:34,950\nLast line." in srt


def test_tank_reaches_the_analytic_steady_state():
    _, h = tank.simulate(tank.K_TRUE, t_end=20000.0)
    assert h[-1] == pytest.approx(tank.steady_state(tank.K_TRUE), rel=1e-3)


def test_calibration_recovers_the_valve_coefficient():
    t_obs, h_obs = tank.sensor()
    k = tank.calibrate(t_obs, h_obs)
    assert k == pytest.approx(tank.K_TRUE, abs=2e-4)
    assert tank.rmse(k, t_obs, h_obs) < 0.03 < tank.rmse(tank.K_GUESS, t_obs, h_obs)


def test_theme_names_of_another_option_map_to_the_same_role():
    opt = image_render.brand.CFG["options"]["e"]
    assert [image_render.resolve_theme(opt, n) for n in ("paper", "ink", "copper")] == ["light", "dark", "amber"]
    assert [image_render.resolve_theme(opt, n) for n in ("night", "day", "signal")] == ["dark", "light", "amber"]
    assert image_render.resolve_theme(opt, "dark") == "dark"
    # option D, the selected one: the week 47 cards say paper, ink and copper
    opt = image_render.brand.CFG["options"]["d"]
    assert [image_render.resolve_theme(opt, n) for n in ("paper", "ink", "copper")] == ["light", "dark", "yellow"]
    assert [image_render.resolve_theme(opt, n) for n in ("amber", "gold")] == ["yellow", "yellow"]


def test_code_font_draws_double_equals_as_two_glyphs_not_a_ligature():
    from PIL import Image as PILImage, ImageDraw

    brand = image_render.brand
    f = brand.code_font("JetBrainsMono", 80)
    adv = f.getlength("=")
    pair = PILImage.new("L", (300, 120), 0)
    ImageDraw.Draw(pair).text((10, 10), "==", font=f, fill=255)
    two = PILImage.new("L", (300, 120), 0)
    d = ImageDraw.Draw(two)
    d.text((10, 10), "=", font=f, fill=255)
    d.text((10 + adv, 10), "=", font=f, fill=255)
    assert pair.tobytes() == two.tobytes()


def _selected_theme(role_name):
    opt = image_render.brand.CFG["options"][image_render.brand.CFG["selected"]]
    return image_render.resolve_theme(opt, role_name)


def test_glossy_cards_get_the_bg_to_bg2_gradient(tmp_path):
    out = image_render.render(folder_with(tmp_path, CARDS["code"]), _selected_theme("paper"))
    im = Image.open(out).convert("RGB")
    assert im.getpixel((30, 30)) != im.getpixel((30, 1170))


def test_footer_badge_has_black_letters_on_gold_in_every_theme(tmp_path):
    # Badge centre (W - M - 44, H - M - 22), size 110: the square spans +-44 px.
    for role in ("paper", "ink", "copper"):
        out = image_render.render(folder_with(tmp_path, CARDS["code"]), _selected_theme(role))
        im = Image.open(out).convert("RGB")
        r, g, b = im.getpixel((1068 - 34, 1090 + 30))   # lower left of the square, below the sheen
        assert r > 200 and g > 150 and b < 120, role      # gold
        badge = im.crop((1068 - 30, 1090 - 14, 1068 + 30, 1090 + 14))
        assert min(sum(badge.getpixel((x, y))) for x in range(badge.width) for y in range(badge.height)) < 120, role   # black ink of L->P


def test_card_accent_ring_sits_top_right_and_the_rule_stops_before_it(tmp_path):
    out = image_render.render(folder_with(tmp_path, CARDS["code"]), _selected_theme("paper"))
    im = Image.open(out).convert("RGB")
    bg = im.getpixel((1150, 102))
    ring_side = [im.getpixel((x, 102)) for x in range(1104, 1116)]   # right side of the ring
    assert min(sum(p) for p in ring_side) < sum(bg) - 150
    rule = [im.getpixel((x, 144)) for x in range(990, 1030)]
    assert any(sum(p) < 500 for p in rule[:10]) and all(sum(p) > sum(bg) - 60 for p in rule[-6:])


def test_caps_upper_cases_words_but_keeps_units_and_symbols():
    caps = image_render.caps
    assert caps("braking at 1.0 m/s², 5 ms callback") == "BRAKING AT 1.0 m/s², 5 ms CALLBACK"
    assert caps("-1 dBTP ceiling") == "-1 dBTP CEILING"
    assert caps("latency (ms)") == "LATENCY (ms)"
    assert caps("Q = 4, meant L/s") == "Q = 4, MEANT L/s"
    assert caps("Da = k * tau") == "Da = k * tau"
    assert caps("10 tanks") == "10 TANKS"
    assert caps("GraphCast, 0.25 degree grid") == "GRAPHCAST, 0.25 DEGREE GRID"
    assert caps("a GPU job (toy)") == "A GPU JOB (TOY)"
    assert caps("Re-rendered, don't") == "RE-RENDERED, DON'T"
    assert caps("V = -2 m3") == "V = -2 m3"


@pytest.mark.parametrize("layout", ["stat", "table"])
def test_card_labels_keep_unit_case_when_drawn(tmp_path, monkeypatch, layout):
    drawn = []
    real_text = image_render.brand.Canvas.text

    def spy(self, xy, s, *args, **kwargs):
        drawn.append(s)
        return real_text(self, xy, s, *args, **kwargs)

    monkeypatch.setattr(image_render.brand.Canvas, "text", spy)
    label = "stop at 1.0 m/s² in 5 ms, -1 dBTP"
    if layout == "stat":
        card = {**CARDS["stat"], "stat": {"value": "0.30 m", "label": label}}
    else:
        card = {**CARDS["table"], "rows": [[label, "toy example"], ["Plain words", "upper case"]]}
    image_render.render(folder_with(tmp_path, card))
    assert "STOP AT 1.0 m/s² IN 5 ms, -1 dBTP" in drawn
    assert not any("M/S" in s or "DBTP" in s or " MS" in s for s in drawn)
    if layout == "table":
        assert "PLAIN WORDS" in drawn
