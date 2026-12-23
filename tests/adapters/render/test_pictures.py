"""The pictures: the knob (layout B) and the key faces (layout A) in the mono and level themes."""

import base64
import io

import pytest
from PIL import Image

from realforce_keyboard.adapters.render import (
    ICONS,
    KEY_SIZE,
    KNOB_SIZE,
    THEMES,
    KeyPicture,
    KnobPicture,
    data_url,
    draw_key,
    draw_knob,
    icon_image,
    theme,
)

KNOB_STATES = [
    KnobPicture("2.2", "mm", rung=1, tone="l22"),
    KnobPicture("1.5", "mm", rung=0, tone="l15", locked=True),
    KnobPicture("3.0", "mm", rung=2, tone="l30"),
    KnobPicture("1.5", "mm", rung=0, tone="l15", marker=True, caption="UNSAVED", caption_tone="mark"),
    KnobPicture("1.5", "mm", rung=0, tone="l15", caption="SAVING...", caption_tone="busy"),
    KnobPicture("Per key", "", rung=None, tone="perkey"),
    KnobPicture("2.2", "mm", rung=1, tone="offline", dimmed=True, caption="VENDOR APP OPEN"),
    KnobPicture("2.2", "mm", rung=1, tone="offline", dimmed=True, caption="NOT CONNECTED"),
    KnobPicture("2.2", "mm", rung=1, tone="l22", caption="NOT APPLIED", caption_tone="mark"),
    KnobPicture("--", "", rung=None, tone="offline", dimmed=True, caption="READING"),
    KnobPicture("2.2", "mm", rung=1, tone="l22", caption="WAIT", caption_tone="mark", marker=True),
    KnobPicture("Per key", "", rung=None, tone="perkey", caption="TURN AGAIN", caption_tone="mark"),
]

KEY_STATES = [
    KeyPicture("keylock-locked", "LOCKED", tone="lock"),
    KeyPicture("keylock-unlocked", "UNLOCKED", tone="neutral"),
    KeyPicture("apc-1-5mm", "1.5 mm", tone="l15"),
    KeyPicture("apc-2-2mm", "2.2 mm", tone="l22", dimmed=True),
    KeyPicture("apc-3-0mm", "3.0 mm", tone="l30"),
    KeyPicture("swap-swapped", "SWAPPED", tone="swap"),
    KeyPicture("swap-normal", "NORMAL", tone="neutral"),
    KeyPicture("info", "AGAZ07", tone="info"),
    KeyPicture("keylock-locked", "VENDOR APP", tone="offline", dimmed=True),
    KeyPicture("save", "UNSAVED", tone="save", marker=True),
    KeyPicture("save", "SAVE", tone="neutral"),
]


@pytest.mark.parametrize("name", THEMES)
@pytest.mark.parametrize("picture", KNOB_STATES, ids=lambda p: f"{p.value}-{p.caption or 'plain'}")
def test_every_knob_state_draws_at_176x112(picture, name):
    img = draw_knob(KnobPicture(**{**picture.__dict__, "theme": name}))
    assert img.size == KNOB_SIZE and img.mode == "RGBA"


@pytest.mark.parametrize("name", THEMES)
@pytest.mark.parametrize("picture", KEY_STATES, ids=lambda p: f"{p.icon}-{p.caption}")
def test_every_key_state_draws_at_144x144(picture, name):
    img = draw_key(KeyPicture(**{**picture.__dict__, "theme": name}))
    assert img.size == KEY_SIZE and img.mode == "RGBA"


def test_pictures_are_deterministic():
    assert draw_knob(KNOB_STATES[0]).tobytes() == draw_knob(KNOB_STATES[0]).tobytes()
    assert data_url(draw_key(KEY_STATES[0])) == data_url(draw_key(KEY_STATES[0]))


def pixels(img: Image.Image, box) -> set:
    return set(img.crop(box).convert("RGB").get_flattened_data())


def near(colours: set, target: tuple[int, int, int], tolerance: int = 10) -> bool:
    return any(all(abs(c[i] - target[i]) <= tolerance for i in range(3)) for c in colours)


def test_the_level_theme_colours_the_lit_rung_and_the_value():
    mono = draw_knob(KnobPicture("2.2", "mm", rung=1, tone="l22"))
    level = draw_knob(KnobPicture("2.2", "mm", rung=1, tone="l22", theme="level"))
    rung = (17, 60, 47, 68)  # the middle rung
    assert near(pixels(mono, rung), (255, 255, 255)) and not near(pixels(mono, rung), (0x34, 0xC7, 0x59))
    assert near(pixels(level, rung), (0x34, 0xC7, 0x59))
    for tone, colour in (("l15", (0x4C, 0x8D, 0xFF)), ("l30", (0xFF, 0x4D, 0x4D))):
        img = draw_knob(KnobPicture("x", "", rung=None, tone=tone, theme="level"))
        assert near(pixels(img, (62, 40, 120, 72)), colour)


def test_the_lit_rung_follows_the_level():
    for rung, y in ((0, 38), (1, 60), (2, 82)):
        img = draw_knob(KnobPicture("x", "", rung=rung, tone="l22"))
        assert near(pixels(img, (17, y, 47, y + 7)), (255, 255, 255))
        others = [o for o in (38, 60, 82) if o != y]
        assert not near(pixels(img, (17, others[0], 19, others[0] + 7)), (255, 255, 255), 40)


def test_dimmed_knobs_are_grey():
    img = draw_knob(KnobPicture("2.2", "mm", rung=1, tone="offline", dimmed=True, theme="level"))
    assert not near(pixels(img, (17, 60, 47, 68)), (0x34, 0xC7, 0x59))
    assert near(pixels(img, (17, 60, 47, 68)), (0x5A, 0x5A, 0x5A))


def test_the_unsaved_marker_and_the_key_lock():
    plain = draw_knob(KnobPicture("2.2", "mm", rung=1, tone="l22"))
    marked = draw_knob(KnobPicture("2.2", "mm", rung=1, tone="l22", marker=True, theme="level"))
    assert near(pixels(marked, (156, 58, 164, 66)), (0xF5, 0xA6, 0x23))
    assert not near(pixels(plain, (156, 58, 164, 66)), (255, 255, 255), 60)
    locked = draw_knob(KnobPicture("2.2", "mm", rung=1, tone="l22", locked=True, theme="level"))
    assert near(pixels(locked, (146, 22, 160, 32)), (0xF5, 0xA6, 0x23))


def test_key_faces_colour_the_accent_in_the_level_theme():
    mono = draw_key(KeyPicture("keylock-locked", "LOCKED", tone="lock"))
    level = draw_key(KeyPicture("keylock-locked", "LOCKED", tone="lock", theme="level"))
    keyhole = (66, 52, 78, 66)
    assert not near(pixels(mono, keyhole), (0xF5, 0xA6, 0x23))
    assert near(pixels(level, keyhole), (0xF5, 0xA6, 0x23), 30)


def test_inactive_keys_are_grey():
    img = draw_key(KeyPicture("apc-2-2mm", "2.2 mm", tone="l22", dimmed=True, theme="level"))
    assert not near(pixels(img, (0, 0, 144, 144)), (255, 255, 255), 30)
    assert not near(pixels(img, (0, 0, 144, 144)), (0x34, 0xC7, 0x59), 30)


def test_the_save_marker():
    img = draw_key(KeyPicture("save", "UNSAVED", tone="save", marker=True, theme="level"))
    assert near(pixels(img, (124, 12, 132, 20)), (0xF5, 0xA6, 0x23))


def test_long_text_fits():
    img = draw_knob(KnobPicture("Per key and more", "", rung=None, tone="perkey", caption="A VERY LONG CAPTION TEXT"))
    assert img.size == KNOB_SIZE
    img = draw_key(KeyPicture("info", "A MUCH TOO LONG CAPTION FOR A KEY", tone="info"))
    assert img.size == KEY_SIZE


def test_data_urls_are_png():
    url = data_url(draw_key(KEY_STATES[0]))
    assert url.startswith("data:image/png;base64,")
    img = Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1])))
    assert img.size == KEY_SIZE


def test_themes():
    assert theme("level").name == "level"
    assert theme("nonsense").name == "mono" and theme(None).name == "mono"
    assert theme("mono").tone("l22") == theme("mono").fg
    assert theme("level").tone("unknown-tone") == theme("level").fg


def test_icons_are_listed():
    assert set(ICONS) >= {"plugin", "apc-adjust", "save", "keylock-locked", "swap-normal", "info"}
    with pytest.raises(KeyError):
        icon_image("nothing", 72)
