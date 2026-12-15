import os
from io import BytesIO
from pathlib import Path

import requests
import streamlit as st
from PIL import Image, ImageOps


MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 25_000_000


def get_config():
    try:
        api_url = st.secrets.get("API_URL")
        token = st.secrets.get("HF_TOKEN", "")
    except FileNotFoundError:
        api_url, token = None, ""

    api_url = (
        api_url
        or os.getenv("API_URL")
        or "http://127.0.0.1:7860"
    ).strip().rstrip("/")

    token = (
        token or os.getenv("HF_TOKEN", "")
    ).strip()

    headers = {}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    return api_url, headers


def check_health():
    api_url, headers = get_config()

    response = requests.get(
        f"{api_url}/health",
        headers=headers,
        timeout=30
    )

    response.raise_for_status()
    return response.json()


def prepare_garment_image(image_bytes):

    with Image.open(BytesIO(image_bytes)) as source:

        image = ImageOps.exif_transpose(source)

        image.thumbnail(
            (2048, 2048),
            Image.Resampling.LANCZOS
        )

        if "A" in image.getbands() or "transparency" in image.info:
            rgba = image.convert("RGBA")
            background = Image.new("RGBA", rgba.size, "white")
            image = Image.alpha_composite(
                background, rgba
            ).convert("RGB")
        else:
            image = image.convert("RGB")

        for quality in (90, 80, 70):

            buffer = BytesIO()

            image.save(
                buffer,
                format="JPEG",
                quality=quality,
                optimize=True
            )

            processed = buffer.getvalue()

            if len(processed) < 9 * 1024 * 1024:
                return processed

    raise ValueError(
        "Unable to compress image below the upload limit."
    )


def predict_garment(image_bytes, filename, content_type):

    processed = prepare_garment_image(image_bytes)

    print(
        f"Image preprocessing: "
        f"{len(image_bytes)/1024**2:.2f} MB -> "
        f"{len(processed)/1024**2:.2f} MB",
        flush=True
    )

    api_url, headers = get_config()

    response = requests.post(
        f"{api_url}/predict/garment",
        headers=headers,
        files={
            "file": (
                Path(filename).stem + ".jpg",
                processed,
                "image/jpeg"
            )
        },
        timeout=180
    )

    response.raise_for_status()
    return response.json()


def predict_label(image_bytes, filename, content_type):

    if len(image_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError(
            "Label photo exceeds 10 MB. "
            "Please crop it around the text."
        )

    with Image.open(BytesIO(image_bytes)) as image:

        if image.width * image.height > MAX_IMAGE_PIXELS:
            raise ValueError(
                "Label photo exceeds 25 megapixels."
            )

    api_url, headers = get_config()

    response = requests.post(
        f"{api_url}/predict/label",
        headers=headers,
        files={
            "file": (
                filename,
                image_bytes,
                content_type or "application/octet-stream"
            )
        },
        timeout=300
    )

    response.raise_for_status()
    return response.json()
