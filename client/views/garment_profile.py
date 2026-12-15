import hashlib
import math

from datetime import date
from decimal import Decimal, InvalidOperation

import streamlit as st

from utils.label_parser import parse_labels
from utils.storage import save_garment, load_garments, get_mode
from views.wardrobe_overview import render_wardrobe_overview


FIELDS = {
    "name": "Garment Name",
    "category": "Category",
    "color": "Color",
    "style": "Style",
    "pattern": "Pattern",
    "brand": "Brand",
    "size": "Size",
    "material": "Material Composition",
    "country_of_origin": "Country of Origin",
    "care_instructions": "Care Instructions",
    "price": "Purchase Price (USD)",
    "purchase_date": "Purchase Date",
    "seller": "Retailer / Seller",
    "notes": "Personal Notes"
}


def reset_review():

    st.session_state["profile_reviewed"] = False


def clear_profile():

    reset_review()

    for field in FIELDS:

        st.session_state[f"profile_{field}"] = ""


def autofill_profile():

    reset_review()

    prediction = st.session_state.get(
        "prediction"
    ) or {}

    predictions = prediction.get(
        "predictions", {}
    )

    for attribute in (
        "category", "color", "style", "pattern"
    ):

        candidates = predictions.get(attribute, [])

        if candidates:

            st.session_state[
                f"profile_{attribute}"
            ] = candidates[0]["label"]

    brand_text = st.session_state.get(
        "brand_edited_text", ""
    )

    care_text = st.session_state.get(
        "care_edited_text", ""
    )

    parsed = parse_labels(brand_text, care_text)

    for field in (
        "brand", "size", "material",
        "country_of_origin", "care_instructions"
    ):

        value = parsed.get(field, "")

        if value:

            st.session_state[
                f"profile_{field}"
            ] = value

    parts = [
        st.session_state.get("profile_color", ""),
        st.session_state.get("profile_pattern", ""),
        st.session_state.get("profile_category", "")
    ]

    suggested_name = " ".join(
        part for part in parts if part
    )

    if suggested_name:

        st.session_state["profile_name"] = suggested_name


def profile_input(field, placeholder=None):

    kwargs = {
        "key": f"profile_{field}",
        "on_change": reset_review
    }

    if placeholder:
        kwargs["placeholder"] = placeholder

    st.text_input(FIELDS[field], **kwargs)


def render_garment_profile(uploaded):

    st.divider()
    st.header("Garment Profile")

    with st.expander("Debug: Label Parser"):

        brand_text = st.session_state.get(
            "brand_edited_text", ""
        )

        care_text = st.session_state.get(
            "care_edited_text", ""
        )

        st.write("Brand OCR Input:")
        st.code(brand_text or "(empty)", language=None)

        st.write("Care OCR Input:")
        st.code(care_text or "(empty)", language=None)

        st.write("Parsed Label Information:")
        st.json(parse_labels(brand_text, care_text))

    if get_mode() == "local":
        st.caption("Local Mode - persistent local storage.")
    else:
        st.caption("Demo Mode - temporary session storage.")

    if uploaded is None:

        clear_profile()

        st.session_state.pop(
            "profile_image_hash", None
        )

        st.info(
            "Upload a garment image to create a profile."
        )

        return

    image_bytes = uploaded.getvalue()

    image_hash = hashlib.sha256(
        image_bytes
    ).hexdigest()

    if st.session_state.get(
        "profile_image_hash"
    ) != image_hash:

        clear_profile()

        st.session_state[
            "profile_image_hash"
        ] = image_hash

    st.write(
        "Review AI predictions and complete "
        "your garment information."
    )

    st.caption(
        "Auto-fill replaces detected fields. "
        "Make sure uploaded labels belong "
        "to the current garment."
    )

    left, right = st.columns(2)

    with left:

        st.button(
            "Auto-fill from AI Results",
            width="stretch",
            on_click=autofill_profile
        )

    with right:

        st.button(
            "Clear Profile",
            width="stretch",
            on_click=clear_profile
        )

    st.subheader("Basic Information")

    profile_input("name")

    left, right = st.columns(2)

    with left:
        profile_input("category")
        profile_input("style")

    with right:
        profile_input("color")
        profile_input("pattern")

    st.subheader("Label Information")

    left, right = st.columns(2)

    with left:
        profile_input("brand")
        profile_input("material")

    with right:
        profile_input("size")
        profile_input("country_of_origin")

    st.text_area(
        "Care Instructions",
        key="profile_care_instructions",
        on_change=reset_review,
        height=160
    )

    st.subheader("Purchase Information")

    left, right = st.columns(2)

    with left:

        profile_input(
            "price",
            placeholder="Optional, e.g. 129.99"
        )

    with right:

        profile_input(
            "purchase_date",
            placeholder="YYYY-MM-DD"
        )

    profile_input("seller")

    st.text_area(
        "Personal Notes",
        key="profile_notes",
        on_change=reset_review
    )

    confirmed = st.checkbox(
        "I have reviewed the garment information.",
        key="profile_reviewed"
    )

    if not st.button(
        "Save to My Wardrobe",
        type="primary",
        width="stretch",
        disabled=not confirmed
    ):
        return

    profile = {
        field: st.session_state.get(
            f"profile_{field}", ""
        ).strip()
        for field in FIELDS
    }

    if not profile["name"]:
        st.error("Please enter a garment name.")
        return

    try:

        if profile["price"]:

            price = Decimal(profile["price"])

            if not price.is_finite() or price < 0:
                raise ValueError()

            profile["price"] = float(
                price.quantize(Decimal("0.01"))
            )

            if not math.isfinite(profile["price"]):
                raise ValueError()

        else:

            profile["price"] = None

    except (
        InvalidOperation, ValueError, OverflowError
    ):

        st.error("Please enter a valid purchase price.")
        return

    if profile["purchase_date"]:

        try:

            profile["purchase_date"] = (
                date.fromisoformat(
                    profile["purchase_date"]
                ).isoformat()
            )

        except ValueError:

            st.error("Please use YYYY-MM-DD format.")
            return

    for label in ("brand", "care"):

        result = st.session_state.get(
            f"{label}_result"
        ) or {}

        profile[f"{label}_ocr_raw"] = (
            result.get("raw_text", "")
        )

        profile[f"{label}_ocr_corrected"] = (
            st.session_state.get(
                f"{label}_edited_text", ""
            )
        )

    prediction = st.session_state.get(
        "prediction"
    ) or {}

    profile["ai_predictions"] = (
        prediction.get("predictions", {})
    )

    try:

        save_garment(profile, image_bytes)

        st.success("Garment saved to My Wardrobe!")

    except Exception:

        st.error(
            "Unable to save garment. "
            "Please check the storage configuration."
        )


def render_wardrobe():

    st.header("My Wardrobe")

    st.caption(
        f"Storage Mode: {get_mode().title()}"
    )

    from utils.catalog_preview import load_catalog_records

    collection = st.selectbox(
        "Collection",
        ["Personal Wardrobe", "Demo Collection"],
        index=1 if get_mode() == "demo" else 0,
        key="wardrobe_collection"
    )

    if collection == "Demo Collection":

        records = load_catalog_records()

        st.caption(
            "Original catalog photos may be replaced "
            "with illustrative previews in the online demo."
        )

        st.caption(
            "Demo collection: original catalog images and category/color labels, with synthetic attributes and purchase records for visualization. "
            "Separate from your personal wardrobe."
        )

        if not records:
            st.warning(
                "Catalog dataset is missing or empty. "
                "Run evaluation/download_testset.py first."
            )
            return

    else:

        records = load_garments()


    st.metric("Total Garments", len(records))

    if not records:

        st.info(
            "Your wardrobe is empty. "
            "Add a garment from AI Scanner."
        )

        return

    render_wardrobe_overview(records)

    st.subheader("Garment Collection")

    cols = st.columns(3)

    for i, record in enumerate(records):

        profile = record["profile"]

        with cols[i % 3]:

            with st.container(border=True):

                st.image(
                    record["image"],
                    width="stretch"
                )

                st.subheader(
                    profile.get("name", "Garment")
                )

                st.caption(
                    " | ".join(
                        value for value in [
                            profile.get("brand", ""),
                            profile.get("category", ""),
                            profile.get("color", "")
                        ]
                        if value
                    )
                )

                price = profile.get("price")

                if price is not None:
                    st.write(f"${price:,.2f}")

                with st.expander("Garment Details"):

                    for field, label in FIELDS.items():

                        value = profile.get(field)

                        if value is not None and value != "":

                            st.write(
                                f"**{label}:** {value}"
                            )
