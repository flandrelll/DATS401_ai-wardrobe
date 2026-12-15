import math

from collections import defaultdict
from datetime import date
from statistics import mean

import plotly.graph_objects as go
import streamlit as st

from utils.storage import load_garments
from utils.catalog_preview import load_catalog_records


# Editorial fashion palette
BACKGROUND = "#FAF8F5"
CARD = "#FFFFFF"
TEXT = "#302B26"
MUTED = "#78624F"
GRID = "#DED6CB"
TAUPE = "#9C8672"
SAGE = "#919D8B"

PALETTE = [
    "#9C8672",
    "#C9B8A3",
    "#919D8B",
    "#B5A0A4",
    "#8FA3B8",
    "#74716D",
    "#D6BE91",
    "#A8A0BA"
]

CATEGORY_COLORS = {
    "Dress": "#9C8672",
    "Jacket": "#C9B8A3",
    "Pants": "#919D8B",
    "Shirt": "#B5A0A4",
    "Skirt": "#8FA3B8",
    "T-shirt": "#74716D",
    "Blouse": "#D6BE91",
    "Sweater": "#A8A0BA",
    "Unknown": "#BBBBBB"
}


def apply_theme(fig, title, height=350):

    fig.update_layout(
        title=dict(
            text=title,
            font=dict(
                family="Georgia",
                size=20,
                color=TEXT
            )
        ),
        font=dict(
            family="Arial",
            color=TEXT,
            size=12
        ),
        paper_bgcolor=BACKGROUND,
        plot_bgcolor=CARD,
        colorway=PALETTE,
        height=height,
        margin=dict(l=15, r=15, t=65, b=35),
        hoverlabel=dict(
            bgcolor=CARD,
            font_color=TEXT
        ),
        legend=dict(
            orientation="h",
            y=-0.18
        )
    )

    fig.update_xaxes(
        gridcolor=GRID,
        zerolinecolor=GRID
    )

    fig.update_yaxes(
        gridcolor=GRID,
        zerolinecolor=GRID
    )

    return fig


def clean_records(records):

    rows = []

    for record in records:

        profile = record["profile"]

        try:
            price = float(profile.get("price"))
            if not math.isfinite(price) or price < 0:
                price = None
        except (TypeError, ValueError, OverflowError):
            price = None

        try:
            purchased = date.fromisoformat(
                str(profile.get("purchase_date", ""))
            )
        except (TypeError, ValueError):
            purchased = None

        rows.append({
            "name": profile.get("name") or "Garment",
            "category": (
                profile.get("category") or "Unknown"
            ),
            "brand": (
                profile.get("brand") or "Unknown"
            ),
            "style": (
                profile.get("style") or "Unknown"
            ),
            "color": (
                profile.get("color") or "Unknown"
            ),
            "price": price,
            "purchase_date": purchased
        })

    return rows


def monthly_spending(rows):

    monthly = defaultdict(float)
    counts = defaultdict(int)

    for row in rows:

        if (
            row["purchase_date"] is not None
            and row["price"] is not None
        ):

            month = row["purchase_date"].strftime("%Y-%m")

            monthly[month] += row["price"]
            counts[month] += 1

    months = []

    if monthly:

        first = min(monthly)
        last = max(monthly)

        year, month = map(int, first.split("-"))

        while True:

            key = f"{year:04d}-{month:02d}"

            months.append(key)

            if key >= last:
                break

            month += 1

            if month == 13:
                year += 1
                month = 1

    values = [monthly[m] for m in months]

    fig = go.Figure(
        go.Bar(
            x=months,
            y=values,
            marker_color=TAUPE,
            customdata=[counts[m] for m in months],
            hovertemplate=(
                "%{x}<br>"
                "Recorded spending: $%{y:,.2f}<br>"
                "Garments: %{customdata}"
                "<extra></extra>"
            )
        )
    )

    fig.update_layout(
        xaxis_title="Purchase Month",
        yaxis_title="Recorded Spending (USD)",
        showlegend=False
    )

    fig.update_xaxes(type="category")
    fig.update_yaxes(tickprefix="$", rangemode="tozero")

    return apply_theme(
        fig,
        "Monthly Spending",
        height=370
    )


def group_spending(rows, field):

    totals = defaultdict(float)

    for row in rows:

        if row["price"] is not None:
            totals[row[field]] += row["price"]

    return dict(
        sorted(
            totals.items(),
            key=lambda item: item[1],
            reverse=True
        )
    )


def category_spending(rows):

    totals = group_spending(rows, "category")

    labels = list(totals)
    values = list(totals.values())

    fig = go.Figure(
        go.Pie(
            labels=labels,
            values=values,
            hole=0.62,
            sort=False,
            textinfo="percent",
            marker=dict(
                colors=[
                    CATEGORY_COLORS.get(
                        label,
                        PALETTE[i % len(PALETTE)]
                    )
                    for i, label in enumerate(labels)
                ]
            ),
            hovertemplate=(
                "%{label}<br>"
                "Spending: $%{value:,.2f}<br>"
                "Share: %{percent}"
                "<extra></extra>"
            )
        )
    )

    fig.add_annotation(
        text=f"${sum(values):,.0f}",
        showarrow=False,
        font=dict(
            family="Georgia",
            size=21,
            color=TEXT
        )
    )

    return apply_theme(
        fig,
        "Spending by Category",
        height=390
    )


def brand_spending(rows):

    totals = group_spending(rows, "brand")

    fig = go.Figure(
        go.Bar(
            x=list(totals.values()),
            y=list(totals),
            orientation="h",
            marker_color=SAGE,
            text=[
                f"${value:,.0f}"
                for value in totals.values()
            ],
            textposition="auto",
            hovertemplate=(
                "%{y}<br>"
                "Spending: $%{x:,.2f}"
                "<extra></extra>"
            )
        )
    )

    fig.update_layout(
        xaxis_title="Recorded Spending (USD)",
        showlegend=False
    )

    fig.update_xaxes(
        tickprefix="$",
        rangemode="tozero"
    )

    fig.update_yaxes(
        autorange="reversed"
    )

    return apply_theme(
        fig,
        "Spending by Brand",
        height=max(390, len(totals) * 35 + 100)
    )


def price_distribution(rows):

    prices = [
        row["price"]
        for row in rows
        if row["price"] is not None
    ]

    fig = go.Figure(
        go.Histogram(
            x=prices,
            nbinsx=10,
            marker=dict(
                color=TAUPE,
                line=dict(
                    color=BACKGROUND,
                    width=1
                )
            ),
            hovertemplate=(
                "Price bin: $%{x}<br>"
                "Garments: %{y}"
                "<extra></extra>"
            )
        )
    )

    fig.update_layout(
        xaxis_title="Purchase Price (USD)",
        yaxis_title="Number of Garments",
        bargap=0.08,
        showlegend=False
    )

    fig.update_xaxes(tickprefix="$")
    fig.update_yaxes(rangemode="tozero")

    return apply_theme(
        fig,
        "Price Distribution"
    )


def price_by_category(rows):

    groups = defaultdict(list)

    for row in rows:

        if row["price"] is not None:

            groups[row["category"]].append(
                row["price"]
            )

    fig = go.Figure()

    for i, (category, prices) in enumerate(
        sorted(groups.items())
    ):

        fig.add_trace(
            go.Box(
                y=prices,
                name=category,
                boxpoints="all",
                jitter=0.25,
                pointpos=0,
                marker_color=CATEGORY_COLORS.get(
                    category,
                    PALETTE[i % len(PALETTE)]
                )
            )
        )

    fig.update_layout(
        xaxis_title="Garment Category",
        yaxis_title="Purchase Price (USD)",
        showlegend=False
    )

    fig.update_yaxes(
        tickprefix="$",
        rangemode="tozero"
    )

    return apply_theme(
        fig,
        "Price Comparison by Category"
    )


def purchase_timeline(rows):

    groups = defaultdict(list)

    for row in rows:

        if (
            row["purchase_date"] is not None
            and row["price"] is not None
        ):

            groups[row["category"]].append(row)

    fig = go.Figure()

    for i, (category, items) in enumerate(
        sorted(groups.items())
    ):

        items.sort(
            key=lambda row: row["purchase_date"]
        )

        fig.add_trace(
            go.Scatter(
                x=[
                    row["purchase_date"]
                    for row in items
                ],
                y=[
                    row["price"]
                    for row in items
                ],
                mode="markers",
                name=category,
                customdata=[
                    [
                        row["name"],
                        row["brand"]
                    ]
                    for row in items
                ],
                marker=dict(
                    size=11,
                    opacity=0.85,
                    color=CATEGORY_COLORS.get(
                        category,
                        PALETTE[i % len(PALETTE)]
                    ),
                    line=dict(
                        width=1,
                        color="#FFFFFF"
                    )
                ),
                hovertemplate=(
                    "%{customdata[0]}<br>"
                    "Brand: %{customdata[1]}<br>"
                    "Date: %{x|%Y-%m-%d}<br>"
                    "Price: $%{y:,.2f}"
                    "<extra></extra>"
                )
            )
        )

    fig.update_layout(
        xaxis_title="Purchase Date",
        yaxis_title="Purchase Price (USD)",
        hovermode="closest"
    )

    fig.update_yaxes(
        tickprefix="$",
        rangemode="tozero"
    )

    return apply_theme(
        fig,
        "Purchase Timeline",
        height=420
    )


def render_analytics():

    st.header("The Wardrobe Report")

    st.caption(
        "Understand your collection and shopping habits."
    )

    collections = [
        "Personal Wardrobe",
        "Demo Collection"
    ]

    default_collection = st.session_state.get(
        "wardrobe_collection",
        "Personal Wardrobe"
    )

    default_index = (
        1 if default_collection == "Demo Collection"
        else 0
    )

    collection = st.selectbox(
        "Collection",
        collections,
        index=default_index,
        key="analytics_collection"
    )

    if collection == "Demo Collection":

        records = load_catalog_records()

        st.info(
            "Demonstration data: prices, purchase dates "
            "and missing attributes are synthetic. "
            "These results are not actual spending records."
        )

    else:

        records = load_garments()

    if not records:

        st.info(
            "No garments available for this collection."
        )

        return

    rows = clean_records(records)

    # Interactive filters
    categories = sorted({
        row["category"]
        for row in rows
    })

    years = sorted({
        row["purchase_date"].year
        for row in rows
        if row["purchase_date"] is not None
    })

    left, right = st.columns(2)

    with left:

        selected_categories = st.multiselect(
            "Garment Category",
            categories,
            key="analytics_category"
        )

    with right:

        selected_year = st.selectbox(
            "Purchase Year",
            ["All Years"] + years,
            key="analytics_year"
        )

    if selected_categories:

        rows = [
            row for row in rows
            if row["category"] in selected_categories
        ]

    if selected_year != "All Years":

        rows = [
            row for row in rows
            if row["purchase_date"] is not None
            and row["purchase_date"].year == selected_year
        ]

    if not rows:

        st.warning(
            "No garments match the selected filters."
        )

        return

    prices = [
        row["price"]
        for row in rows
        if row["price"] is not None
    ]

    dated_prices = [
        row for row in rows
        if row["purchase_date"] is not None
        and row["price"] is not None
    ]

    # KPI summary
    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Recorded Spending",
        f"${sum(prices):,.2f}" if prices else "N/A"
    )

    col2.metric(
        "Average Price",
        f"${mean(prices):,.2f}" if prices else "N/A"
    )

    col3.metric(
        "Garments",
        len(rows)
    )

    col4.metric(
        "Highest Price",
        f"${max(prices):,.2f}" if prices else "N/A"
    )

    st.caption(
        f"Price coverage: {len(prices)}/{len(rows)} garments. "
        f"Price and date coverage: "
        f"{len(dated_prices)}/{len(rows)} garments."
    )

    if not prices:

        st.info(
            "Add purchase prices to garment profiles "
            "to unlock spending analytics."
        )

        return

    st.divider()

    # Time-based analysis
    if dated_prices:

        st.plotly_chart(
            monthly_spending(rows),
            width="stretch",
            key="analytics_monthly"
        )

    else:

        st.info(
            "Purchase dates are needed "
            "for monthly spending analysis."
        )

    # Spending composition
    if sum(prices) > 0:

        left, right = st.columns(2)

        with left:

            st.plotly_chart(
                category_spending(rows),
                width="stretch",
                key="analytics_category_spending"
            )

        with right:

            st.plotly_chart(
                brand_spending(rows),
                width="stretch",
                key="analytics_brand_spending"
            )

    else:

        st.caption(
            "Spending composition is unavailable "
            "because total recorded spending is zero."
        )

    st.divider()

    # Price analysis
    left, right = st.columns(2)

    with left:

        st.plotly_chart(
            price_distribution(rows),
            width="stretch",
            key="analytics_price_distribution"
        )

    with right:

        st.plotly_chart(
            price_by_category(rows),
            width="stretch",
            key="analytics_price_boxplot"
        )

    # Purchase events
    if dated_prices:

        st.plotly_chart(
            purchase_timeline(rows),
            width="stretch",
            key="analytics_timeline"
        )

    st.caption(
        "Missing prices are excluded from monetary statistics. "
        "Records without purchase dates are excluded from "
        "time-based charts. Months without recorded purchases "
        "are displayed as zero recorded spending."
    )
