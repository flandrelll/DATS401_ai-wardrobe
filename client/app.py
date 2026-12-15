import hashlib
import time

import plotly.graph_objects as go
import requests
import streamlit as st
from views.model_lab import render_model_lab
from views.analytics import render_analytics
from utils.ui import render_header

from utils.api_client import check_health, predict_garment
from utils.storage import get_mode

from views.label_scanner import (
    render_label_scanner,
    reset_label_state
)

from views.garment_profile import (
    render_garment_profile,
    render_wardrobe
)


st.set_page_config(
    page_title="AI Wardrobe",
    layout="wide",
    initial_sidebar_state="collapsed"
)

render_header()


# Sidebar: system settings only
with st.sidebar:

    st.title("AI Wardrobe")
    st.caption("Version 0.2.0")

    st.caption(
        f"Storage Mode: {get_mode().title()}"
    )

    if get_mode() == "demo":

        st.info(
            "Demo data is temporary and "
            "specific to this browser session."
        )

    if st.button("Check Server Connection"):

        try:

            health = check_health()

            st.success("Server connected")
            st.json(health)

        except requests.HTTPError as exc:

            st.error(
                f"HTTP error: {exc.response.status_code}"
            )

        except requests.RequestException:

            st.error("Unable to connect to the server.")


if get_mode() == "demo":

    st.caption(
        "Online demonstration. Personal uploads are sent "
        "to the remote AI server. Saved garments are "
        "temporary and session-specific. Please do not "
        "upload sensitive images."
    )

    def reset_session_wardrobe():
        st.session_state.pop(
            "wardrobe_demo_records", None
        )

    with st.sidebar:

        st.button(
            "Reset Session Wardrobe",
            on_click=reset_session_wardrobe,
            width="stretch"
        )

        st.caption(
            "Removes garments saved in this session. "
            "The preset demo collection is unchanged."
        )


# Session State
for key in ("prediction", "image_hash", "latency"):

    st.session_state.setdefault(key, None)


# Horizontal Navigation
scanner, wardrobe, analytics, lab = st.tabs([
    "AI Scanner",
    "My Wardrobe",
    "Timeline & Analytics",
    "Model Lab"
])


# ==================================================
# Tab 1: AI Scanner
# ==================================================

with scanner:

    st.header("AI Garment Scanner")

    st.write(
        "Upload a garment photo to analyze its attributes."
    )

    left, right = st.columns([1, 1.4])

    with left:

        uploaded = st.file_uploader(
            "Garment Image",
            type=["jpg", "jpeg", "png", "webp"],
            key="garment_upload"
        )

        image_bytes = (
            uploaded.getvalue()
            if uploaded is not None
            else None
        )

        image_hash = (
            hashlib.sha256(image_bytes).hexdigest()
            if image_bytes is not None
            else None
        )

        previous_hash = st.session_state.image_hash

        if image_hash != previous_hash:

            st.session_state.prediction = None
            st.session_state.latency = None
            st.session_state.image_hash = image_hash

            if previous_hash is not None:
                reset_label_state()

        if uploaded is not None:

            st.image(
                image_bytes,
                caption="Uploaded garment",
                width="stretch"
            )

            if st.button(
                "Analyze Garment",
                type="primary",
                width="stretch"
            ):

                st.session_state.prediction = None
                st.session_state.latency = None

                try:

                    with st.spinner(
                        "Analyzing garment..."
                    ):

                        start = time.perf_counter()

                        st.session_state.prediction = (
                            predict_garment(
                                image_bytes,
                                uploaded.name,
                                uploaded.type
                            )
                        )

                        st.session_state.latency = (
                            time.perf_counter() - start
                        )

                except requests.HTTPError as exc:

                    st.error(
                        f"Server error: "
                        f"{exc.response.status_code}"
                    )

                except requests.Timeout:

                    st.error("Model inference timed out.")

                except requests.RequestException:

                    st.error("Unable to reach the AI server.")

                except (ValueError, OSError) as exc:

                    st.error(
                        f"Image could not be processed: {exc}"
                    )

    with right:

        st.subheader("AI Analysis")

        result = st.session_state.prediction

        if uploaded is not None and result is not None:

            predictions = result["predictions"]

            attributes = [
                "category",
                "color",
                "style",
                "pattern"
            ]

            cols = st.columns(2)

            for i, attribute in enumerate(attributes):

                candidates = predictions.get(
                    attribute, []
                )

                with cols[i % 2]:

                    st.caption(attribute.title())

                    st.subheader(
                        candidates[0]["label"]
                        if candidates
                        else "Unknown"
                    )

            st.divider()

            selected = st.selectbox(
                "Explore prediction scores",
                attributes
            )

            candidates = predictions.get(
                selected, []
            )[:5]

            scores = [
                item["relative_score"]
                for item in candidates
            ]

            fig = go.Figure(
                go.Bar(
                    x=scores,
                    y=[
                        item["label"]
                        for item in candidates
                    ],
                    orientation="h",
                    text=scores,
                    texttemplate="%{text:.1%}",
                    textposition="auto"
                )
            )

            fig.update_layout(
                title=f"{selected.title()} - Top 5",
                yaxis=dict(
                    autorange="reversed"
                ),
                xaxis=dict(
                    range=[0, 1],
                    tickformat=".0%",
                    title="Relative Matching Score"
                ),
                showlegend=False
            )

            st.plotly_chart(
                fig,
                width="stretch",
                key="scanner_scores"
            )

            st.info(
                "Matching scores are relative to candidate "
                "labels, not calibrated probabilities of "
                "correctness. Please review the predictions."
            )

            if st.session_state.latency is not None:

                st.caption(
                    f"Request latency: "
                    f"{st.session_state.latency:.2f} seconds"
                )

            with st.expander("Raw Model Output"):

                st.json({
                    k: v
                    for k, v in result.items()
                    if k != "embedding"
                })

        else:

            st.info(
                "Upload and analyze a garment to view results."
            )

    render_label_scanner()

    render_garment_profile(uploaded)


# ==================================================
# Tab 2: My Wardrobe
# ==================================================

with wardrobe:

    render_wardrobe()


# ==================================================
# Tab 3: Timeline & Analytics
# ==================================================

with analytics:
    render_analytics()


# ==================================================
# Tab 4: Model Lab
# ==================================================

with lab:
    render_model_lab()
