from random import randint
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageDraw, ImageFont

from django.conf import settings
from django.core.files.base import ContentFile

from core.constants import (
    AVATAR_BG_MAX,
    AVATAR_BG_MIN,
    AVATAR_FONT_RATIO,
    AVATAR_SIZE,
    AVATAR_TEXT_COLOR,
)


def random_color() -> tuple[int, int, int]:
    """
    returns a random moderately saturated color
    for the avatar background
    """
    r = randint(AVATAR_BG_MIN, AVATAR_BG_MAX)
    g = randint(AVATAR_BG_MIN, AVATAR_BG_MAX)
    b = randint(AVATAR_BG_MIN, AVATAR_BG_MAX)

    return (r, g, b)


def _load_avatar_font(size=110) -> ImageFont:
    """
    load the font for generating an avatar with backup options
    """
    font_candidates = [
        Path(settings.BASE_DIR)
        / "static"
        / "fonts"
        / "Neue_Haas_Grotesk_Display_Pro_75_Bold.otf",
        "arial.ttf",
        "DejaVuSans-Bold.ttf",
    ]

    for candidate in font_candidates:
        try:
            return ImageFont.truetype(str(candidate), size)
        except OSError:
            continue

    return ImageFont.load_default(size=size)


def generate_avatar(name: str) -> ContentFile:
    """
    generates an avatar with the first letter of the name
    on a solid background
    """
    size = AVATAR_SIZE

    image = Image.new("RGB", (size, size), bg_color)
    bg_color = random_color()
    draw = ImageDraw.Draw(image)
    letter = (name.strip()[0] if name and name.strip() else "?").upper()
    font_size = int(AVATAR_SIZE * AVATAR_FONT_RATIO)
    font = _load_avatar_font(size=font_size)
    bbox = draw.textbbox((0, 0), letter, font=font)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    draw.text(
        ((size - w) / 2 - bbox[0], (size - h) / 2 - bbox[1]),
        letter,
        fill=AVATAR_TEXT_COLOR,
        font=font,
    )
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name=f"avatar_{uuid4().hex}.png")