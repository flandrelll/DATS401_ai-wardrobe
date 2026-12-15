import os
from io import BytesIO

from PIL import Image, ImageDraw


COLORS = {
    "black": "#302B26",
    "white": "#FFFFFF",
    "ivory": "#EEE5D0",
    "cream": "#E5D9C4",
    "blue": "#809FC2",
    "navy": "#263B60",
    "pink": "#D8AEB7",
    "mauve": "#B598B0",
    "purple": "#9C83BA",
    "green": "#919D8B",
    "yellow": "#E5C75E",
    "beige": "#D6C5A8",
    "gray": "#969696",
    "charcoal": "#555555"
}


def create_placeholder(category, color, sample_id):

    image = Image.new(
        "RGB", (360, 480), "#F0EBE3"
    )

    draw = ImageDraw.Draw(image)

    fill = COLORS.get(
        color.lower(), "#C9B8A3"
    )

    outline = "#78624F"

    category_key = category.lower()

    if category_key == "dress":

        points = [
            (135, 100), (160, 88),
            (180, 120), (200, 88),
            (225, 100), (210, 210),
            (275, 345), (85, 345),
            (150, 210)
        ]

    elif category_key == "skirt":

        points = [
            (130, 140), (230, 140),
            (275, 345), (85, 345)
        ]

    elif category_key == "pants":

        points = [
            (120, 105), (240, 105),
            (250, 350), (195, 350),
            (180, 210), (165, 350),
            (110, 350)
        ]

    else:

        sleeve = (
            185 if category_key == "t-shirt"
            else 270
        )

        points = [
            (130, 100), (160, 90),
            (180, 115), (200, 90),
            (230, 100), (280, sleeve),
            (240, sleeve + 15), (225, 165),
            (225, 320), (135, 320),
            (135, 165), (120, sleeve + 15),
            (80, sleeve)
        ]

    draw.polygon(
        points,
        fill=fill,
        outline=outline,
        width=2
    )

    draw.text(
        (180, 390),
        category.upper(),
        fill="#302B26",
        anchor="mm"
    )

    draw.text(
        (180, 415),
        color + " / " + sample_id,
        fill="#78624F",
        anchor="mm"
    )

    draw.text(
        (180, 450),
        "ILLUSTRATIVE - NOT ORIGINAL PHOTO",
        fill="#78624F",
        anchor="mm"
    )

    buffer = BytesIO()

    image.save(
        buffer,
        format="PNG"
    )

    return buffer.getvalue()


def catalog_image(path, row):

    public_preview = (
        os.getenv("WARDROBE_PUBLIC_DEMO", "0")
        == "1"
    )

    if path.is_file() and not public_preview:

        return path.read_bytes()

    return create_placeholder(
        row.get("category") or "Unknown",
        row.get("color") or "Unknown",
        row.get("sample_id") or "Demo"
    )
