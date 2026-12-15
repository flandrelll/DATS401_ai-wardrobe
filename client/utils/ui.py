import base64
from pathlib import Path
from io import BytesIO

import streamlit as st
from PIL import Image, ImageOps


ASSETS = Path(__file__).resolve().parents[1] / "assets"

BACKGROUND = ASSETS / "wardrobe_background.jpg"

# Change to True for a subtle full-page background.
FULL_PAGE_BACKGROUND = True


@st.cache_data
def load_background(path, modified_time):

    with Image.open(path) as source:

        image = ImageOps.exif_transpose(source).convert("RGB")

        image.thumbnail(
            (1920, 1920),
            Image.Resampling.LANCZOS
        )

        buffer = BytesIO()

        image.save(
            buffer,
            format="JPEG",
            quality=85
        )

    encoded = base64.b64encode(
        buffer.getvalue()
    ).decode("utf-8")

    return f"data:image/jpeg;base64,{encoded}"


def render_header():

    background = ""

    if BACKGROUND.exists():

        try:
            background = load_background(
                str(BACKGROUND),
                BACKGROUND.stat().st_mtime_ns
            )
        except (OSError, ValueError):
            background = ""

    hero_background = (
        "linear-gradient(90deg, "
        "rgba(250,248,245,0.98) 0%, "
        "rgba(250,248,245,0.84) 35%, "
        "rgba(250,248,245,0.12) 100%)"
    )

    if background:
        hero_background += f", url('{background}')"

    page_style = ""

    if FULL_PAGE_BACKGROUND and background:

        page_style = f"""
        .stApp {{
            background-image:
                linear-gradient(
                    rgba(250,248,245,0.96),
                    rgba(250,248,245,0.96)
                ),
                url('{background}');
            background-size: cover;
            background-attachment: fixed;
        }}
        """

    st.html(f"""
    <style>

    {page_style}

    .wardrobe-hero {{
        background-image: {hero_background};
        background-color: #E6DED2;
        background-size: cover;
        background-position: center;
        min-height: 280px;
        border-radius: 16px;
        padding: 48px;
        margin-bottom: 24px;
        border: 1px solid #DED6CB;
        display: flex;
        flex-direction: column;
        justify-content: center;
    }}

    .wardrobe-eyebrow {{
        font-size: 11px;
        font-weight: 500;
        letter-spacing: 4px;
        color: #78624F;
        margin-bottom: 12px;
    }}

    .wardrobe-title {{
        font-family: Georgia, serif;
        font-size: clamp(42px, 5vw, 76px);
        font-weight: 400;
        letter-spacing: -2px;
        color: #302B26;
        line-height: 1.15;
        margin: 0;
    }}

    .wardrobe-subtitle {{
        font-size: 16px;
        color: #78624F;
        margin-top: 14px;
        max-width: 320px;
    }}

    .wardrobe-edition {{
        font-size: 10px;
        color: #78624F;
        letter-spacing: 3px;
        margin-top: 24px;
    }}

    @media (max-width: 768px) {{

        .wardrobe-hero {{
            min-height: 220px;
            padding: 24px;
        }}

        .wardrobe-title {{
            font-size: 40px;
        }}

    }}

    </style>

    <section class="wardrobe-hero">

        <div class="wardrobe-eyebrow">
            THE ART OF PERSONAL STYLE
        </div>

        <h1 class="wardrobe-title">
            AI Wardrobe
        </h1>

        <div class="wardrobe-subtitle">
            Curate your closet.
            Understand your style.
        </div>

        <div class="wardrobe-edition">
            THE DIGITAL CLOSET / VOL. 01
        </div>

    </section>
    """)

