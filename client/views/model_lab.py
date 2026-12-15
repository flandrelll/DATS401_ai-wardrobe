import csv
import json
import math

from collections import Counter
from pathlib import Path
from statistics import mean, median

import plotly.graph_objects as go
import streamlit as st


ROOT = Path(__file__).resolve().parents[2]

RESULT_FILE = (
    ROOT / "evaluation/results/garment_predictions.csv"
)

DATA_DIR = ROOT / "data/evaluation/catalog_test"

BACKGROUND = "#FAF8F5"
TEXT = "#302B26"
MUTED = "#78624F"
GRID = "#DED6CB"
TAUPE = "#C9B8A3"
SAGE = "#919D8B"
ROSE = "#B5A0A4"

CATEGORY_GROUPS = {
    "pants": "Pants",
    "trousers": "Pants",
    "jeans": "Pants",
    "shirt": "Shirt / Blouse",
    "blouse": "Shirt / Blouse"
}

COLOR_GROUPS = {
    "navy": "Blue",
    "navy blue": "Blue",
    "blue": "Blue",
    "cream": "Cream / Ivory",
    "ivory": "Cream / Ivory",
    "charcoal": "Gray",
    "grey": "Gray",
    "gray": "Gray",
    "mauve": "Purple",
    "purple": "Purple"
}


def load_results():

    if not RESULT_FILE.is_file():
        return []

    with RESULT_FILE.open(
        encoding="utf-8-sig", newline=""
    ) as file:
        return list(csv.DictReader(file))


def normalize_label(value, attribute, grouped=False):

    value = str(value or "").strip()

    if not grouped:
        return value or "Unknown"

    mapping = (
        CATEGORY_GROUPS
        if attribute == "category"
        else COLOR_GROUPS
    )

    return mapping.get(
        value.casefold(),
        value.title()
    ) or "Unknown"


def get_pairs(rows, attribute, grouped=False):

    return [
        (
            normalize_label(
                row.get(f"ground_truth_{attribute}"),
                attribute,
                grouped
            ),
            normalize_label(
                row.get(f"predicted_{attribute}"),
                attribute,
                grouped
            )
        )
        for row in rows
    ]


def calculate_metrics(pairs):

    if not pairs:
        return {
            "accuracy": 0,
            "macro_f1": 0,
            "correct": 0,
            "total": 0,
            "per_class": []
        }

    actual = Counter(a for a, p in pairs)
    predicted = Counter(p for a, p in pairs)

    correct = sum(a == p for a, p in pairs)

    per_class = []

    for label in sorted(actual):

        tp = sum(
            a == label and p == label
            for a, p in pairs
        )

        precision = (
            tp / predicted[label]
            if predicted[label]
            else 0
        )

        recall = tp / actual[label]

        f1 = (
            2 * precision * recall
            / (precision + recall)
            if precision + recall
            else 0
        )

        per_class.append({
            "label": label,
            "support": actual[label],
            "correct": tp,
            "precision": precision,
            "recall": recall,
            "f1": f1
        })

    return {
        "accuracy": correct / len(pairs),
        "macro_f1": mean(
            item["f1"] for item in per_class
        ),
        "correct": correct,
        "total": len(pairs),
        "per_class": per_class
    }


def get_candidates(row, attribute):

    try:
        candidates = json.loads(
            row.get(f"{attribute}_candidates", "[]")
        )

        if not isinstance(candidates, list):
            return []

        return [
            item for item in candidates
            if isinstance(item, dict)
            and item.get("label")
        ]

    except (TypeError, ValueError):
        return []


def calculate_top_k(rows, attribute, k, grouped):

    hits = []

    for row in rows:

        candidates = get_candidates(
            row, attribute
        )

        if len(candidates) < k:
            continue

        actual = normalize_label(
            row.get(f"ground_truth_{attribute}"),
            attribute,
            grouped
        )

        labels = [
            normalize_label(
                candidate["label"],
                attribute,
                grouped
            )
            for candidate in candidates[:k]
        ]

        hits.append(actual in labels)

    return (
        sum(hits) / len(hits) if hits else None,
        len(hits)
    )


def apply_theme(fig, title, height=380):

    fig.update_layout(
        title=dict(
            text=title,
            font=dict(
                family="Georgia",
                color=TEXT,
                size=20
            )
        ),
        paper_bgcolor=BACKGROUND,
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="Arial",
            color=TEXT,
            size=12
        ),
        height=height,
        margin=dict(
            l=25, r=25, t=65, b=55
        ),
        legend=dict(
            orientation="h",
            y=-0.22
        )
    )

    fig.update_xaxes(gridcolor=GRID)
    fig.update_yaxes(gridcolor=GRID)

    return fig


def comparison_chart(rows):

    labels = [
        "Category Accuracy",
        "Category Macro F1",
        "Color Accuracy",
        "Color Macro F1"
    ]

    fig = go.Figure()

    for grouped, name, color in [
        (False, "Exact Match", TAUPE),
        (True, "Grouped Labels", SAGE)
    ]:

        category = calculate_metrics(
            get_pairs(rows, "category", grouped)
        )

        colors = calculate_metrics(
            get_pairs(rows, "color", grouped)
        )

        values = [
            category["accuracy"],
            category["macro_f1"],
            colors["accuracy"],
            colors["macro_f1"]
        ]

        fig.add_trace(
            go.Bar(
                x=labels,
                y=values,
                name=name,
                marker_color=color,
                text=[
                    f"{v:.1%}" for v in values
                ],
                textposition="auto",
                hovertemplate=(
                    "%{x}<br>%{y:.2%}"
                    "<extra></extra>"
                )
            )
        )

    fig.update_layout(barmode="group")

    fig.update_yaxes(
        range=[0, 1],
        tickformat=".0%"
    )

    return apply_theme(
        fig, "Evaluation Under Different Label Taxonomies",
        430
    )


def confusion_chart(pairs, attribute):

    actual_labels = sorted(
        set(a for a, p in pairs)
    )

    predicted_labels = sorted(
        set(p for a, p in pairs)
        | set(actual_labels)
    )

    counts = Counter(pairs)

    matrix = [
        [
            counts[(a, p)]
            for p in predicted_labels
        ]
        for a in actual_labels
    ]

    fig = go.Figure(
        go.Heatmap(
            z=matrix,
            x=predicted_labels,
            y=actual_labels,
            text=matrix,
            texttemplate="%{text}",
            colorscale=[
                [0, "#F5F0E9"],
                [0.5, "#C9B8A3"],
                [1, "#71846B"]
            ],
            hovertemplate=(
                "Actual: %{y}<br>"
                "Predicted: %{x}<br>"
                "Count: %{z}"
                "<extra></extra>"
            ),
            colorbar=dict(title="Count")
        )
    )

    fig.update_layout(
        xaxis_title="Predicted Label",
        yaxis_title="Ground Truth"
    )

    fig.update_xaxes(
        side="bottom",
        tickangle=-35
    )

    fig.update_yaxes(
        autorange="reversed"
    )

    return apply_theme(
        fig,
        f"{attribute.title()} Confusion Matrix",
        max(450, len(actual_labels) * 38 + 150)
    )


def recall_chart(metrics, attribute):

    items = sorted(
        metrics["per_class"],
        key=lambda item: (
            -item["recall"], item["label"]
        )
    )

    fig = go.Figure(
        go.Bar(
            x=[item["recall"] for item in items],
            y=[item["label"] for item in items],
            orientation="h",
            marker_color=[
                SAGE if item["recall"] >= 0.8 else ROSE
                for item in items
            ],
            text=[
                f"{item['correct']}/{item['support']}"
                f" ({item['recall']:.1%})"
                for item in items
            ],
            textposition="auto"
        )
    )

    fig.update_xaxes(
        range=[0, 1],
        tickformat=".0%",
        title="Recall"
    )

    fig.update_yaxes(
        autorange="reversed"
    )

    return apply_theme(
        fig,
        f"Recall by {attribute.title()}",
        max(330, len(items) * 35 + 100)
    )


def top_k_chart(rows, attribute, grouped):

    labels = []
    values = []
    coverage = []

    for k in (1, 3, 5):

        accuracy, count = calculate_top_k(
            rows, attribute, k, grouped
        )

        if accuracy is None:
            continue

        labels.append(f"Top-{k}")
        values.append(accuracy)
        coverage.append(count)

    fig = go.Figure(
        go.Bar(
            x=labels,
            y=values,
            marker_color=[TAUPE, SAGE, "#71846B"][:len(values)],
            text=[
                f"{value:.1%}"
                for value in values
            ],
            textposition="auto",
            customdata=coverage,
            hovertemplate=(
                "%{x}: %{y:.2%}<br>"
                "Evaluable samples: %{customdata}"
                "<extra></extra>"
            )
        )
    )

    fig.update_yaxes(
        range=[0, 1],
        tickformat=".0%"
    )

    return apply_theme(
        fig,
        f"{attribute.title()} Top-K Accuracy"
    )


def get_latency_records(rows):

    results = []

    for row in rows:

        try:
            value = float(row["latency_seconds"])

            if math.isfinite(value) and value >= 0:
                results.append(
                    (row["sample_id"], value)
                )

        except (TypeError, ValueError, KeyError):
            continue

    return results


def render_latency(rows):

    st.subheader("System Performance")

    records = get_latency_records(rows)

    if not records:
        st.info("No latency measurements available.")
        return

    values = [value for _, value in records]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Mean Request Latency",
        f"{mean(values):.3f} s"
    )

    col2.metric(
        "Median Request Latency",
        f"{median(values):.3f} s"
    )

    col3.metric(
        "Maximum Latency",
        f"{max(values):.3f} s"
    )

    fig = go.Figure(
        go.Scatter(
            x=[sample for sample, _ in records],
            y=values,
            mode="lines+markers",
            line=dict(color="#9C8672"),
            marker=dict(color="#78624F"),
            hovertemplate=(
                "%{x}<br>%{y:.3f} seconds"
                "<extra></extra>"
            )
        )
    )

    fig.update_layout(
        xaxis_title="Sample ID",
        yaxis_title="Request Latency (seconds)"
    )

    st.plotly_chart(
        apply_theme(fig, "Request Latency by Sample"),
        width="stretch",
        key="lab_latency_line"
    )

    histogram = go.Figure(
        go.Histogram(
            x=values,
            nbinsx=15,
            marker_color=SAGE
        )
    )

    histogram.update_layout(
        xaxis_title="Request Latency (seconds)",
        yaxis_title="Number of Requests"
    )

    st.plotly_chart(
        apply_theme(
            histogram, "Latency Distribution"
        ),
        width="stretch",
        key="lab_latency_histogram"
    )

    st.caption(
        "Request latency includes client preprocessing, "
        "network communication and server response time. "
        "It is not pure model inference time."
    )


def render_score_analysis(rows, attribute, grouped):

    correct_scores = []
    incorrect_scores = []

    for row in rows:

        candidates = get_candidates(
            row, attribute
        )

        if not candidates:
            continue

        try:
            score = float(
                candidates[0]["relative_score"]
            )

            if not math.isfinite(score):
                continue

        except (TypeError, ValueError, KeyError):
            continue

        actual, predicted = get_pairs(
            [row], attribute, grouped
        )[0]

        if actual == predicted:
            correct_scores.append(score)
        else:
            incorrect_scores.append(score)

    fig = go.Figure()

    for name, values, color in [
        ("Correct", correct_scores, SAGE),
        ("Incorrect", incorrect_scores, ROSE)
    ]:

        if values:

            fig.add_trace(
                go.Box(
                    y=values,
                    name=name,
                    boxpoints="all",
                    jitter=0.3,
                    marker_color=color
                )
            )

    fig.update_layout(
        yaxis_title="Top-1 Relative Matching Score",
        showlegend=False
    )

    if not correct_scores and not incorrect_scores:
        st.info("Matching scores unavailable.")
        return

    st.plotly_chart(
        apply_theme(
            fig,
            "Matching Scores: Correct vs. Incorrect"
        ),
        width="stretch",
        key="lab_matching_scores"
    )

    st.caption(
        "Relative matching scores are not calibrated "
        "probabilities of correctness."
    )


def render_error_gallery(rows, attribute, grouped):

    st.subheader("Misclassification Analysis")

    errors = []

    for row in rows:

        actual, predicted = get_pairs(
            [row], attribute, grouped
        )[0]

        if actual != predicted:
            errors.append((row, actual, predicted))

    st.caption(
        f"{len(errors)} misclassified samples "
        f"out of {len(rows)} successful requests."
    )

    if not errors:
        st.success("No errors under this evaluation mode.")
        return

    categories = sorted(
        set(actual for _, actual, _ in errors)
    )

    selected = st.selectbox(
        "Filter by actual label",
        ["All"] + categories,
        key="lab_error_filter"
    )

    if selected != "All":

        errors = [
            item for item in errors
            if item[1] == selected
        ]

    columns = st.columns(3)

    for i, (row, actual, predicted) in enumerate(errors):

        with columns[i % 3]:

            with st.container(border=True):

                path = (
                    DATA_DIR / row["image_path"]
                ).resolve()

                if (
                    path.is_relative_to(DATA_DIR.resolve())
                    and path.is_file()
                ):

                    st.image(
                        str(path),
                        width="stretch"
                    )

                st.caption(row["sample_id"])

                st.write(
                    row.get("product_name") or "Garment"
                )

                st.write(
                    f"Ground Truth: **{actual}**"
                )

                st.write(
                    f"Prediction: **{predicted}**"
                )

                with st.expander("Original labels and scores"):

                    st.write(
                        "Original ground truth:",
                        row.get(f"ground_truth_{attribute}")
                    )

                    st.write(
                        "Original prediction:",
                        row.get(f"predicted_{attribute}")
                    )

                    for item in get_candidates(
                        row, attribute
                    )[:5]:

                        st.write(
                            item["label"],
                            item.get("relative_score", "")
                        )


def render_model_lab():

    st.header("Inside the Intelligence")

    st.caption(
        "Model performance, reliability and limitations."
    )

    all_rows = load_results()

    if not all_rows:

        st.info(
            "Run evaluation/evaluate_garments.py "
            "to generate model evaluation results."
        )

        return

    rows = [
        row for row in all_rows
        if row.get("status") == "success"
    ]

    st.info(
        "Evaluation uses original catalog annotations "
        "and actual API predictions. Synthetic wardrobe "
        "attributes are excluded."
    )

    st.caption(
        f"Successful requests: {len(rows)}/{len(all_rows)}. "
        f"Expected test set size: 30."
    )

    if not rows:
        st.warning("No successful model predictions.")
        return

    if len(rows) != 30:
        st.warning(
            "Evaluation is incomplete. Metrics below "
            "use successful requests only."
        )

    mode = st.radio(
        "Evaluation Mode",
        ["Exact Match", "Grouped Labels"],
        horizontal=True,
        key="lab_evaluation_mode"
    )

    grouped = mode == "Grouped Labels"

    if grouped:

        st.warning(
            "Grouped evaluation uses exploratory, "
            "post-hoc label mappings. It does not "
            "represent improvement in model weights "
            "or independently validated performance."
        )

    with st.expander("Evaluation methodology"):

        st.write(
            "Exact Match compares original labels. "
            "Grouped Labels combines related categories "
            "and colors into broader classes."
        )

        st.json({
            "category_mapping": CATEGORY_GROUPS,
            "color_mapping": COLOR_GROUPS
        })

        st.write(
            "Macro F1 averages F1 over classes "
            "represented in the ground truth. "
            "Predictions outside those classes remain errors."
        )

    category = calculate_metrics(
        get_pairs(rows, "category", grouped)
    )

    color = calculate_metrics(
        get_pairs(rows, "color", grouped)
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Category Accuracy",
        f"{category['accuracy']:.1%}"
    )

    c2.metric(
        "Category Macro F1",
        f"{category['macro_f1']:.3f}"
    )

    c3.metric(
        "Color Accuracy",
        f"{color['accuracy']:.1%}"
    )

    c4.metric(
        "Color Macro F1",
        f"{color['macro_f1']:.3f}"
    )

    st.plotly_chart(
        comparison_chart(rows),
        width="stretch",
        key="lab_evaluation_comparison"
    )

    st.divider()

    attribute = st.selectbox(
        "Explore Model Attribute",
        ["category", "color"],
        format_func=str.title,
        key="lab_attribute"
    )

    pairs = get_pairs(
        rows, attribute, grouped
    )

    metrics = calculate_metrics(pairs)

    st.plotly_chart(
        confusion_chart(pairs, attribute),
        width="stretch",
        key="lab_confusion_matrix"
    )

    left, right = st.columns(2)

    with left:

        st.plotly_chart(
            recall_chart(metrics, attribute),
            width="stretch",
            key="lab_recall"
        )

    with right:

        st.plotly_chart(
            top_k_chart(
                rows, attribute, grouped
            ),
            width="stretch",
            key="lab_top_k"
        )

        st.caption(
            "Top-K uses the original ranked candidates. "
            "Requests with fewer than K candidates "
            "are excluded from that metric."
        )

    render_score_analysis(
        rows, attribute, grouped
    )

    st.divider()

    render_error_gallery(
        rows, attribute, grouped
    )

    st.divider()

    render_latency(rows)

    with st.expander("Evaluation Limitations"):

        st.write(
            "- Small, balanced catalog test set.\n"
            "- Catalog photos may differ from user photos.\n"
            "- Pretraining overlap is unknown.\n"
            "- Grouped labels are exploratory mappings.\n"
            "- Style and pattern lack verified ground truth.\n"
            "- OCR evaluation is separate."
        )

    st.download_button(
        "Download Evaluation Results",
        data=RESULT_FILE.read_bytes(),
        file_name="garment_predictions.csv",
        mime="text/csv"
    )
