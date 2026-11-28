"""Segment summary bar chart (matplotlib only)."""

from __future__ import annotations

import math
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.axes import Axes

from ._utils import r_round2

_METRICS = ("customers", "orders", "revenue", "aov")
_DEFAULT_COLOR = "#0f1a34"


def _title_case(value: str) -> str:
    return " ".join(part[:1].upper() + part[1:] for part in value.split(" "))


def rfm_plot_segment_summary(
    summary: pd.DataFrame,
    metric: str = "customers",
    sort: bool = False,
    ascending: bool = False,
    flip: bool = False,
    bar_color: str | None = None,
    plot_title: str | None = None,
    xaxis_label: str | None = None,
    yaxis_label: str | None = None,
    bar_labels: bool = True,
    ax: Axes | None = None,
) -> Axes:
    """Draw a bar chart of one segment-summary metric.

    Parameters
    ----------
    summary : pandas.DataFrame
        Output of :func:`rfm_segment_summary`.
    metric : {"customers", "orders", "revenue", "aov"}, default "customers"
        Column to plot.
    sort : bool, default False
        Sort the bars by ``metric``.
    ascending : bool, default False
        Sort ascending instead of descending (only used when ``sort``).
    flip : bool, default False
        Draw horizontal bars.
    bar_color : str, optional
        Bar colour; defaults to the R package's ``#0f1a34``.
    plot_title, xaxis_label, yaxis_label : str, optional
        Labels.  Defaults match the R chart's wording.
    bar_labels : bool, default True
        Annotate each bar with its value.
    ax : matplotlib.axes.Axes, optional
        Draw into this axes instead of a new figure.

    Returns
    -------
    matplotlib.axes.Axes
        The axes that was drawn into.

    Examples
    --------
    >>> import matplotlib
    >>> matplotlib.use("Agg")
    >>> import pandas as pd
    >>> from rfmkit import (
    ...     load_orders, rfm_table_order, rfm_segment, rfm_segment_summary,
    ...     rfm_plot_segment_summary,
    ... )
    >>> orders = load_orders()
    >>> table = rfm_table_order(
    ...     orders[["customer_id", "order_date", "revenue"]],
    ...     "customer_id",
    ...     "order_date",
    ...     "revenue",
    ...     pd.Timestamp("2026-01-01"),
    ... )
    >>> seg = rfm_segment(
    ...     table,
    ...     ["Champions", "Potential Loyalist", "Loyal Customers", "Promising",
    ...      "New Customers", "Can't Lose Them", "At Risk", "Need Attention",
    ...      "About To Sleep", "Lost"],
    ...     [5, 3, 2, 3, 4, 1, 1, 1, 2, 1],
    ...     [5, 5, 4, 4, 5, 2, 2, 3, 3, 1],
    ...     [5, 3, 2, 1, 1, 3, 2, 3, 1, 1],
    ...     [5, 5, 4, 3, 3, 4, 5, 5, 3, 5],
    ...     [5, 2, 2, 3, 1, 4, 4, 3, 1, 1],
    ...     [5, 5, 4, 5, 5, 5, 5, 5, 4, 5],
    ... )
    >>> ax = rfm_plot_segment_summary(rfm_segment_summary(seg))
    >>> type(ax).__name__
    'Axes'
    """
    if not isinstance(summary, pd.DataFrame):
        raise TypeError("summary must be a pandas.DataFrame from rfm_segment_summary()")
    if metric not in _METRICS:
        raise ValueError(
            f"metric must be one of {', '.join(_METRICS)}; got {metric!r}"
        )
    for column in ("segment", metric):
        if column not in summary.columns:
            raise KeyError(f"column not found: {column}")

    data = summary[["segment", metric]].copy()
    data["segment"] = data["segment"].astype(str)
    if sort:
        data = data.sort_values(metric, ascending=bool(ascending), kind="mergesort")

    segments = data["segment"].tolist()
    values = data[metric].to_numpy(dtype=np.float64)
    color = bar_color or _DEFAULT_COLOR
    title = plot_title or f"{_title_case(metric)}  Distribution by Segment"
    xlab = xaxis_label or "Segment"
    ylab = yaxis_label or _title_case(metric)

    if ax is None:
        _, ax = plt.subplots()

    positions = np.arange(len(values))
    if flip:
        ax.barh(positions, values, color=color)
        ax.set_yticks(positions, labels=segments)
        ax.set_xlabel(ylab)
        ax.set_ylabel(xlab)
        if bar_labels:
            for pos, value in zip(positions, values):
                if pd.isna(value):
                    continue
                offset = abs(value) * 0.02 if value else 0.02
                ax.text(
                    value + (offset if value >= 0 else -offset),
                    pos,
                    _format_label(metric, value),
                    va="center",
                    ha="left" if value >= 0 else "right",
                )
    else:
        ax.bar(positions, values, color=color)
        ax.set_xticks(positions, labels=segments, rotation=45, ha="right")
        ax.set_xlabel(xlab)
        ax.set_ylabel(ylab)
        if bar_labels:
            for pos, value in zip(positions, values):
                if pd.isna(value):
                    continue
                offset = abs(value) * 0.02 if value else 0.02
                ax.text(
                    pos,
                    value + (offset if value >= 0 else -offset),
                    _format_label(metric, value),
                    ha="center",
                    va="bottom" if value >= 0 else "top",
                )

    ax.set_title(title)
    if len(values) > 0:
        # The category axis holds the bars (y when flipped, x otherwise); the
        # value axis gets the R-style top padding and the zero baseline.
        category_limits = (-0.5, len(values) - 0.5)
        if flip:
            ax.set_ylim(*category_limits)
        else:
            ax.set_xlim(*category_limits)
        if not np.isnan(values).all():
            top = float(np.nanmax(values))
            bottom = float(np.nanmin(values))
            value_limits: tuple[float, float] | None = None
            if top > 0:
                value_limits = (
                    min(0.0, bottom * 1.15),
                    math.ceil(top * 1.15),
                )
            elif top < 0:
                value_limits = (
                    math.floor(bottom * 1.15),
                    0.0,
                )
            if value_limits is not None:
                if flip:
                    ax.set_xlim(*value_limits)
                else:
                    ax.set_ylim(*value_limits)
    ax.figure.tight_layout()
    return ax


def _format_label(metric: str, value: Any) -> str:
    if metric in ("revenue", "aov"):
        rounded = float(r_round2(np.asarray([value], dtype=np.float64))[0])
        return f"{rounded:.2f}"
    return f"{value:.0f}"
