"""The icons of the rounded family, drawn with Pillow from the geometry of design/scripts/gen-icons.mjs."""

import pytest

from realforce_keyboard.adapters.render import ICONS, icon_image

WHITE = (255, 255, 255, 255)
BLUE = (0x60, 0xA5, 0xFA, 255)


@pytest.mark.parametrize("name", ICONS)
@pytest.mark.parametrize("size", [56, 72, 144])
def test_every_icon_draws_at_every_size(name, size):
    img = icon_image(name, size)
    assert img.size == (size, size) and img.mode == "RGBA"
    alpha = img.getchannel("A")
    assert alpha.getbbox() is not None  # something is drawn
    assert alpha.getpixel((0, 0)) == 0  # on transparent, with a margin


@pytest.mark.parametrize("name", ICONS)
def test_icons_keep_the_12px_margin(name):
    box = icon_image(name, 144).getchannel("A").point(lambda a: 255 if a > 60 else 0).getbbox()
    assert box[0] >= 10 and box[1] >= 10 and box[2] <= 134 and box[3] <= 134, box


def test_the_accent_takes_its_own_colour():
    img = icon_image("save", 144, WHITE, BLUE)
    colours = {c[:3] for c in img.get_flattened_data() if c[3] == 255}
    assert (0x60, 0xA5, 0xFA) in colours and (255, 255, 255) in colours


def test_a_background_tile():
    img = icon_image("plugin", 144, WHITE, BLUE, background=(17, 20, 24, 255))
    assert img.getpixel((72, 4))[:3] == (17, 20, 24)
    assert img.getpixel((0, 0))[3] == 0  # the tile has rounded corners


def test_icons_are_deterministic():
    assert icon_image("info", 72).tobytes() == icon_image("info", 72).tobytes()


def test_the_three_apc_levels_differ():
    images = [icon_image(f"apc-{x}", 72).tobytes() for x in ("1-5mm", "2-2mm", "3-0mm")]
    assert len(set(images)) == 3
