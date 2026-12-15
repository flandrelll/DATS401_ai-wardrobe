import os
import requests
import streamlit as st


def get_config():
    try:
        api_url = st.secrets.get("API_URL")
        token = st.secrets.get("HF_TOKEN", "")
    except FileNotFoundError:
        api_url = None
        token = ""

    api_url = (
        api_url
        or os.getenv("API_URL")
        or "http://127.0.0.1:7860"
    ).rstrip("/")

    token = token or os.getenv("HF_TOKEN", "")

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


def predict_garment(image_bytes, filename, content_type):
    api_url, headers = get_config()

    response = requests.post(
        f"{api_url}/predict/garment",
        headers=headers,
        files={
            "file": (
                filename,
                image_bytes,
                content_type
            )
        },
        timeout=180
    )

    response.raise_for_status()

    return response.json()
