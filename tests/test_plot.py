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
    assert ax.get_title() == f"{metric.title()}  Distribution by Segment"
    plt.close(ax.figure)


@pytest.mark.parametrize("flip", [False, True])
def test_axis_limits_follow_orientation(flip):
    ax = rfm_plot_segment_summary(SUMMARY, metric="customers", flip=flip)
    values = SUMMARY["customers"].to_numpy()
    n = len(values)
    if flip:
        # Category axis is y and must enclose exactly the three bars.
        assert ax.get_ylim() == pytest.approx((-0.5, n - 0.5))
        # Value axis is x and gets the R-style limit above the maximum.
        assert ax.get_xlim()[0] == 0.0
        assert ax.get_xlim()[1] == 52.0
        assert ax.get_xlim()[1] >= values.max()
        for bar, value in zip(ax.patches, values):
            assert bar.get_width() == pytest.approx(value)
    else:
        # Category axis is x and must enclose exactly the three bars.
        assert ax.get_xlim() == pytest.approx((-0.5, n - 0.5))
        # Value axis is y and gets the R-style limit above the maximum.
        assert ax.get_ylim()[0] == 0.0
        assert ax.get_ylim()[1] == 52.0
        assert ax.get_ylim()[1] >= values.max()
        for bar, value in zip(ax.patches, values):
            assert bar.get_height() == pytest.approx(value)
    plt.close(ax.figure)


@pytest.mark.parametrize("flip", [False, True])
def test_bar_labels_sit_on_the_value_axis(flip):
    ax = rfm_plot_segment_summary(SUMMARY, metric="customers", flip=flip)
    values = SUMMARY["customers"].tolist()
    assert len(ax.texts) == len(values)
    for position, text in enumerate(ax.texts):
        x, y = text.get_position()
        assert text.get_text() == f"{values[position]:.0f}"
        if flip:
            assert y == pytest.approx(position)  # category axis
            assert x > values[position]  # value axis, past the bar end
        else:
            assert x == pytest.approx(position)  # category axis
            assert y > values[position]  # value axis, above the bar end
    plt.close(ax.figure)


def test_decimal_bar_labels_use_r_rounding():
    summary = SUMMARY.copy()
    summary.loc[0, "aov"] = 103.385
    ax = rfm_plot_segment_summary(summary, metric="aov")
    labels = [text.get_text() for text in ax.texts]
    assert labels[0] == "103.39"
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
