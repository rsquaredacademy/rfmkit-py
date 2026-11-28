"""Plot tests; Agg only, no interactive backend."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg", force=True)

import matplotlib.pyplot as plt
import pandas as pd
import pytest

from rfmkit import rfm_plot_segment_summary

SUMMARY = pd.DataFrame(
    {
        "segment": ["Champions", "At Risk", "Others"],
        "customers": [20, 35, 45],
        "orders": [140, 90, 60],
        "revenue": [7000.0, 3000.0, 1500.0],
        "aov": [50.0, 33.33, 25.0],
    }
)


@pytest.mark.parametrize("metric", ["customers", "orders", "revenue", "aov"])
@pytest.mark.parametrize("sort", [False, True])
@pytest.mark.parametrize("ascending", [False, True])
@pytest.mark.parametrize("flip", [False, True])
def test_every_metric_sort_flip_combination(metric, sort, ascending, flip):
    ax = rfm_plot_segment_summary(
        SUMMARY,
        metric=metric,
        sort=sort,
        ascending=ascending,
        flip=flip,
    )
    assert type(ax).__name__ == "Axes"
    assert len(ax.patches) == len(SUMMARY)
    assert ax.get_title() == f"{metric.title()} Distribution by Segment"
    plt.close(ax.figure)


def test_draws_into_given_axes():
    fig, ax = plt.subplots()
    returned = rfm_plot_segment_summary(SUMMARY, ax=ax)
    assert returned is ax
    assert len(ax.patches) == len(SUMMARY)
    plt.close(fig)


def test_labels_can_be_overridden():
    ax = rfm_plot_segment_summary(
        SUMMARY,
        metric="revenue",
        bar_color="#123456",
        plot_title="Revenue by segment",
        xaxis_label="Segments",
        yaxis_label="Revenue (USD)",
        bar_labels=False,
    )
    assert ax.get_title() == "Revenue by segment"
    assert ax.get_xlabel() == "Segments"
    assert ax.get_ylabel() == "Revenue (USD)"
    assert [text.get_text() for text in ax.texts] == []
    plt.close(ax.figure)


def test_flip_swaps_axis_labels():
    ax = rfm_plot_segment_summary(SUMMARY, metric="orders", flip=True)
    assert ax.get_xlabel() == "Orders"
    assert ax.get_ylabel() == "Segment"
    plt.close(ax.figure)


def test_invalid_metric_names_the_argument():
    with pytest.raises(ValueError, match="metric"):
        rfm_plot_segment_summary(SUMMARY, metric="profit")


def test_empty_summary_renders():
    empty = SUMMARY.iloc[0:0].copy()
    ax = rfm_plot_segment_summary(empty)
    assert len(ax.patches) == 0
    plt.close(ax.figure)
