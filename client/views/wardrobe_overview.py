from collections import Counter

import plotly.graph_objects as go
import streamlit as st


# Editorial theme
BACKGROUND = "rgba(0,0,0,0)"
TEXT = "#302B26"
MUTED = "#786F65"
GRID = "#DED6CB"

TAUPE = "#9C8672"
SAGE = "#919D8B"
ROSE = "#B5A0A4"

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
    "dress": "#9C8672",
    "jacket": "#C9B8A3",
    "pants": "#919D8B",
    "shirt": "#B5A0A4",
    "skirt": "#8FA3B8",
    "t-shirt": "#74716D",
    "blouse": "#D6BE91",
    "sweater": "#A8A0BA"
}

COLOR_MAP = {
    "white": "#FFFFFF",
    "ivory": "#EEE5D0",
    "cream": "#F1E6C9",
    "off white": "#F5F1E8",
    "black": "#222222",
    "gray": "#969696",
    "grey": "#969696",
    "charcoal": "#505050",
    "beige": "#CFC1A7",
    "brown": "#896B55",
    "blue": "#7996BB",
    "navy": "#263B60",
    "navy blue": "#263B60",
    "green": "#84967C",
    "olive": "#80845B",
    "red": "#A94E4E",
    "pink": "#CCA4B0",
    "purple": "#9885B5",
    "mauve": "#B598B0",
    "yellow": "#DCC66A",
    "orange": "#D39A65",
    "multicolor": "#A89B89",
    "unknown": "#B8B5B0"
}


def count_attribute(records, field):

    values = []

    for record in records:

        value = record["profile"].get(field)

        value = (
            str(value).strip()
            if value is not None
            else ""
        )

        values.append(value or "Unknown")

    # Merge case variants while retaining
    # original brand capitalization.
    counts = Counter()
    labels = {}

    for value in values:

        key = value.casefold()

        labels.setdefault(key, value)
        counts[key] += 1

    return Counter({
        labels[key]: count
        for key, count in counts.items()
    })


def dominant_value(counts):

    known = {
        label: count
        for label, count in counts.items()
        if label.casefold() != "unknown"
    }

    if not known:
        return "Unknown"

    maximum = max(known.values())

    return ", ".join(
        label
        for label, count in known.items()
        if count == maximum
    )


def apply_theme(fig, title, height=350):

    fig.update_layout(
        title=dict(
            text=title,
            x=0.01,
            font=dict(
                family="Georgia",
                size=19,
                color=TEXT
            )
        ),
        font=dict(
            family="Arial",
            size=12,
            color=TEXT
        ),
        paper_bgcolor=BACKGROUND,
        plot_bgcolor=BACKGROUND,
        colorway=PALETTE,
        height=height,
        margin=dict(
            l=15, r=20, t=55, b=50
        ),
        legend=dict(
            orientation="h",
            font=dict(
                size=11,
                color=TEXT
            ),
            x=0,
            y=-0.15
        ),
        hoverlabel=dict(
            bgcolor="#FAF8F5",
            bordercolor=GRID,
            font_color=TEXT
        )
    )

    fig.update_xaxes(
        gridcolor=GRID,
        zeroline=False,
        tickfont=dict(color=MUTED)
    )

    fig.update_yaxes(
        gridcolor=GRID,
        zeroline=False,
        tickfont=dict(color=TEXT)
    )

    return fig


def category_chart(counts):

    items = counts.most_common()

    labels = [label for label, _ in items]
    values = [count for _, count in items]

    fig = go.Figure(
        go.Pie(
            labels=labels,
            values=values,
            hole=0.64,
            sort=False,
            textinfo="percent",
            textposition="auto",
            textfont=dict(size=12),
            marker=dict(
                colors=[
                    CATEGORY_COLORS.get(
                        label.casefold(),
                        PALETTE[i % len(PALETTE)]
                    )
                    for i, label in enumerate(labels)
                ],
                line=dict(
                    color="#FAF8F5",
                    width=2
                )
            ),
            hovertemplate=(
                "%{label}<br>"
                "Garments: %{value}<br>"
                "Share: %{percent}"
                "<extra></extra>"
            )
        )
    )

    fig.add_annotation(
        x=0.5,
        y=0.5,
        text=(
            f"<b>{sum(values)}</b><br>"
            "<span style='font-size:11px'>PIECES</span>"
        ),
        font=dict(
            family="Georgia",
            size=29,
            color=TEXT
        ),
        showarrow=False
    )

    return apply_theme(
        fig,
        "Category Distribution",
        height=370
    )


def distribution_chart(counts, title, color):

    items = counts.most_common()
    total = sum(counts.values())

    labels = [label for label, _ in items]
    quantities = [count for _, count in items]

    percentages = [
        count / total * 100
        for count in quantities
    ]

    fig = go.Figure(
        go.Bar(
            x=percentages,
            y=labels,
            orientation="h",
            marker=dict(
                color=color,
                line=dict(width=0)
            ),
            customdata=quantities,
            text=[
                f"{n} ({p:.1f}%)"
                for n, p in zip(
                    quantities,
                    percentages
                )
            ],
            textposition="outside",
            textfont=dict(
                size=11,
                color=TEXT
            ),
            cliponaxis=False,
            hovertemplate=(
                "%{y}<br>"
                "Garments: %{customdata}<br>"
                "Share: %{x:.1f}%"
                "<extra></extra>"
            )
        )
    )

    fig.update_layout(
        bargap=0.30,
        showlegend=False
    )

    fig.update_xaxes(
        range=[0, 115],
        tickvals=[0, 20, 40, 60, 80, 100],
        ticksuffix="%",
        title="Share of Wardrobe",
        showgrid=True
    )

    fig.update_yaxes(
        autorange="reversed",
        showgrid=False,
        automargin=True
    )

    fig = apply_theme(
        fig,
        title,
        height=max(370, len(items) * 34 + 120)
    )

    fig.update_layout(
        margin=dict(
            l=15, r=45, t=55, b=50
        )
    )

    return fig


def color_palette_chart(counts):

    total = sum(counts.values())

    fig = go.Figure()

    for label, count in counts.most_common():

        color = COLOR_MAP.get(
            label.casefold(),
            "#B8B5B0"
        )

        fig.add_trace(
            go.Bar(
                x=[count / total * 100],
                y=["Wardrobe"],
                name=label,
                orientation="h",
                marker=dict(
                    color=color,
                    line=dict(
                        color="#DED6CB",
                        width=0.7
                    )
                ),
                customdata=[count],
                hovertemplate=(
                    f"{label}<br>"
                    "Garments: %{customdata}<br>"
                    "Share: %{x:.1f}%"
                    "<extra></extra>"
                )
            )
        )

    fig.update_layout(
        barmode="stack",
        bargap=0,
        showlegend=True
    )

    fig.update_xaxes(
        range=[0, 100],
        visible=False
    )

    fig.update_yaxes(
        visible=False
    )

    fig = apply_theme(
        fig,
        "Wardrobe Color Palette",
        height=230
    )

    fig.update_layout(
        legend=dict(
            traceorder="normal",
            orientation="h",
            y=-0.18
        ),
        margin=dict(
            l=15, r=15, t=55, b=85
        )
    )

    return fig


def show_chart(fig, key):

    st.plotly_chart(
        fig,
        width="stretch",
        theme=None,
        config={
            "displayModeBar": False
        },
        key=key
    )


def render_wardrobe_overview(records):

    if not records:

        st.info("No garments in this collection.")
        return

    category = count_attribute(
        records, "category"
    )

    style = count_attribute(
        records, "style"
    )

    color = count_attribute(
        records, "color"
    )

    pattern = count_attribute(
        records, "pattern"
    )

    brand = count_attribute(
        records, "brand"
    )

    st.subheader("Wardrobe Overview")

    left, middle, right = st.columns(3)

    left.metric(
        "Garment Categories",
        sum(
            label.casefold() != "unknown"
            for label in category
        )
    )

    middle.metric(
        "Dominant Style",
        dominant_value(style)
    )

    right.metric(
        "Dominant Color",
        dominant_value(color)
    )

    col1, col2 = st.columns(2)

    with col1:

        show_chart(
            category_chart(category),
            "wardrobe_category_chart"
        )

    with col2:

        show_chart(
            distribution_chart(
                style,
                "Personal Style Profile",
                SAGE
            ),
            "wardrobe_style_chart"
        )

    show_chart(
        color_palette_chart(color),
        "wardrobe_color_chart"
    )

    col3, col4 = st.columns(2)

    with col3:

        show_chart(
            distribution_chart(
                pattern,
                "Pattern Distribution",
                ROSE
            ),
            "wardrobe_pattern_chart"
        )

    with col4:

        show_chart(
            distribution_chart(
                brand,
                "Brand Distribution",
                TAUPE
            ),
            "wardrobe_brand_chart"
        )

    st.caption(
        "Statistics are based on the selected collection. "
        "Missing attributes are counted as Unknown. "
        "Color swatches are illustrative."
    )
