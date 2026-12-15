import hashlib
import time

from io import BytesIO

import requests
import streamlit as st

from PIL import Image, ImageDraw, ImageOps
from utils.api_client import predict_label


def reset_label_state():

    st.session_state["label_upload_generation"] = (
        st.session_state.get("label_upload_generation", 0) + 1
    )

    for label in ("brand", "care"):

        for suffix in (
            "result", "hash", "edited_text", "latency"
        ):

            st.session_state.pop(
                f"{label}_{suffix}", None
            )


def render_single_label(label_name, key):

    st.subheader(label_name)

    generation = st.session_state.get(
        "label_upload_generation", 0
    )

    uploaded = st.file_uploader(
        f"Upload {label_name}",
        type=["jpg", "jpeg", "png", "webp"],
        key=f"{key}_upload_{generation}"
    )

    result_key = f"{key}_result"
    hash_key = f"{key}_hash"
    text_key = f"{key}_edited_text"
    latency_key = f"{key}_latency"

    if uploaded is None:

        for k in (
            result_key, hash_key, text_key, latency_key
        ):
            st.session_state.pop(k, None)

        return

    image_bytes = uploaded.getvalue()

    image_hash = hashlib.sha256(
        image_bytes
    ).hexdigest()

    if st.session_state.get(hash_key) != image_hash:

        st.session_state[hash_key] = image_hash
        st.session_state[result_key] = None
        st.session_state[text_key] = ""
        st.session_state[latency_key] = None

    st.image(image_bytes, width="stretch")

    if st.button(
        f"Scan {label_name}",
        key=f"{key}_button",
        width="stretch"
    ):

        st.session_state[result_key] = None
        st.session_state[text_key] = ""
        st.session_state[latency_key] = None

        try:

            with st.spinner("Recognizing text..."):

                start = time.perf_counter()

                result = predict_label(
                    image_bytes,
                    uploaded.name,
                    uploaded.type
                )

                st.session_state[result_key] = result
                st.session_state[text_key] = result.get(
                    "raw_text", ""
                )

                st.session_state[latency_key] = (
                    time.perf_counter() - start
                )

        except requests.HTTPError as exc:
            st.error(
                f"OCR server error: {exc.response.status_code}"
            )

        except requests.Timeout:
            st.error("OCR inference timed out.")

        except requests.RequestException:
            st.error("Unable to reach the OCR server.")

        except (ValueError, OSError) as exc:
            st.error(str(exc))

    result = st.session_state.get(result_key)

    if result is None or not result.get("lines"):

        if result is not None:
            st.warning("No readable text detected.")

        st.text_area(
            "Enter label text manually (optional)",
            key=text_key,
            height=150
        )

        return

    col1, col2 = st.columns(2)

    col1.metric(
        "Detected Lines",
        result["line_count"]
    )

    score = result.get("mean_recognition_score")

    col2.metric(
        "Mean OCR Score",
        f"{score:.1%}" if score is not None else "N/A"
    )

    if st.session_state.get(latency_key) is not None:

        st.caption(
            f"Request latency: "
            f"{st.session_state[latency_key]:.2f} seconds"
        )

    st.text_area(
        "Review and correct recognized text",
        key=text_key,
        height=200
    )

    st.info(
        "OCR may miss or misread text. "
        "Please compare with the original label."
    )

    with st.expander("Original OCR Output"):

        st.code(result["raw_text"], language=None)

    with st.expander("Recognition Scores"):

        for line in result["lines"]:

            score = float(line["recognition_score"])

            st.text(line["text"])

            st.progress(
                max(0.0, min(1.0, score)),
                text=f"Recognition score: {score:.1%}"
            )

        st.caption(
            "Recognition scores are not calibrated "
            "probabilities of correctness."
        )

    with st.expander("OCR Bounding Boxes"):

        with Image.open(BytesIO(image_bytes)) as source:

            image = ImageOps.exif_transpose(
                source
            ).convert("RGB")

        draw = ImageDraw.Draw(image)

        for line in result["lines"]:

            points = [
                tuple(point)
                for point in line["polygon"]
            ]

            if len(points) >= 3:

                color = (
                    "green"
                    if line["recognition_score"] >= 0.8
                    else "orange"
                )

                draw.line(
                    points + [points[0]],
                    fill=color,
                    width=max(3, max(image.size)//400)
                )

        st.image(image, width="stretch")

        st.caption(
            "Green: score >= 0.8. "
            "Orange: score below 0.8. "
            "Visualization threshold only."
        )


def render_label_scanner():

    st.divider()
    st.header("Garment Label Scanner")

    st.write(
        "Upload optional brand and care labels "
        "to extract additional garment information."
    )

    left, right = st.columns(2)

    with left:
        render_single_label("Brand Label", "brand")

    with right:
        render_single_label("Care Label", "care")
