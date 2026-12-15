import hashlib
import time

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

from utils.api_client import check_health, predict_garment


st.set_page_config(
    page_title="AI Wardrobe",
    page_icon="AW",
    layout="wide"
)

st.title("AI Wardrobe")
st.caption("Your intelligent digital wardrobe")

# Sidebar
with st.sidebar:
    st.title("AI Wardrobe")
    st.caption("Version 0.1.0")

    page = st.radio(
        "Navigation",
        [
            "AI Scanner",
            "My Wardrobe",
            "Timeline & Analytics",
            "Model Lab"
        ]
    )

    st.divider()

    if st.button("Check Server Connection"):
        try:
            health = check_health()
            st.success("Server connected")
            st.json(health)

        except requests.HTTPError as e:
            st.error(f"HTTP error: {e.response.status_code}")

        except requests.RequestException:
            st.error("Unable to connect to the server.")


# Session state
defaults = {
    "prediction": None,
    "image_hash": None,
    "latency": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# AI Scanner
if page == "AI Scanner":

    st.header("AI Garment Scanner")
    st.write("Upload a garment photo to analyze its attributes.")

    left, right = st.columns([1, 1.4])

    with left:

        uploaded = st.file_uploader(
            "Garment Image",
            type=["jpg", "jpeg", "png", "webp"]
        )

        if uploaded is not None:

            image_bytes = uploaded.getvalue()
            image_hash = hashlib.sha256(image_bytes).hexdigest()

            if image_hash != st.session_state.image_hash:
                st.session_state.prediction = None
                st.session_state.latency = None
                st.session_state.image_hash = image_hash

            st.image(
                image_bytes,
                caption="Uploaded garment",
                use_container_width=True
            )

            if st.button(
                "Analyze Garment",
                type="primary",
                use_container_width=True
            ):

                st.session_state.prediction = None

                try:
                    with st.spinner("Analyzing garment..."):

                        start = time.perf_counter()

                        result = predict_garment(
                            image_bytes,
                            uploaded.name,
                            uploaded.type
                        )

                        st.session_state.prediction = result

                        st.session_state.latency = (
                            time.perf_counter() - start
                        )

                except requests.HTTPError as e:
                    st.error(
                        f"Server error: {e.response.status_code}"
                    )

                except requests.Timeout:
                    st.error("Model inference timed out.")

                except requests.RequestException:
                    st.error("Unable to reach the AI server.")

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

                top = predictions[attribute][0]

                with cols[i % 2]:
                    st.metric(
                        attribute.title(),
                        top["label"]
                    )

            st.divider()

            selected = st.selectbox(
                "Explore prediction scores",
                attributes
            )

            df = pd.DataFrame(
                predictions[selected]
            ).head(5)

            fig = px.bar(
                df,
                x="relative_score",
                y="label",
                orientation="h",
                text="relative_score",
                title=f"{selected.title()} - Top 5"
            )

            fig.update_traces(
                texttemplate="%{text:.1%}",
                textposition="auto"
            )

            fig.update_layout(
                yaxis=dict(autorange="reversed"),
                xaxis=dict(
                    range=[0, 1],
                    tickformat=".0%"
                ),
                xaxis_title="Relative Matching Score",
                yaxis_title=None,
                showlegend=False
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            st.info(
                "Matching scores are relative to candidate "
                "labels, not calibrated probabilities of "
                "correctness. Please review the predictions."
            )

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
            st.info("Upload and analyze a garment to view results.")


elif page == "My Wardrobe":

    st.header("My Wardrobe")
    st.info("Wardrobe database integration coming next.")


elif page == "Timeline & Analytics":

    st.header("Timeline & Analytics")
    st.info("Garment lifecycle tracking coming next.")


elif page == "Model Lab":

    st.header("Model Lab")
    st.info("Model evaluation results will appear here.")
