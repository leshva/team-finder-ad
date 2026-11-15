from random import randint
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageDraw, ImageFont

from django.conf import settings
from django.core.files.base import ContentFile


def random_color() -> tuple[int, int, int]:
    """
    returns a random moderately saturated color
    for the avatar background
    """
    r = randint(50, 150)
    g = randint(50, 150)
    b = randint(50, 150)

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

    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def generate_avatar(name: str) -> ContentFile:
    """
    generates an avatar with the first letter of the name
    on a solid background
    """
    size = 200
    bg_color = random_color()
    text_color = (255, 255, 255)
    image = Image.new("RGB", (size, size), bg_color)
    draw = ImageDraw.Draw(image)
    letter = (name.strip()[0] if name and name.strip() else "?").upper()
    font = _load_avatar_font(size=110)
    bbox = draw.textbbox((0, 0), letter, font=font)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    draw.text(
        ((size - w) / 2 - bbox[0], (size - h) / 2 - bbox[1]),
        letter,
        fill=text_color,
        font=font,
    )
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name=f"avatar_{uuid4().hex}.png")