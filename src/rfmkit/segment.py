"""RFM segmentation and segment summaries.

Ported from R ``rfm`` 0.5.1 (``rfm_segment()`` and
``rfm_segment_summary()``).
"""

from __future__ import annotations

import math
from typing import Any, Mapping

import numpy as np
import pandas as pd

from ._utils import r_round2
from .table import RFMTable

_SEGMENT_ORDER = [
    "customer_id",
    "segment",
    "rfm_score",
    "transaction_count",
    "recency_days",
    "amount",
    "recency_score",
    "frequency_score",
    "monetary_score",
]


def _rfm_frame(table: Any) -> pd.DataFrame:
    if isinstance(table, RFMTable):
        return table.rfm
    if isinstance(table, pd.DataFrame):
        return table
    if isinstance(table, Mapping) and "rfm" in table:
        rfm = table["rfm"]
        if isinstance(rfm, pd.DataFrame):
            return rfm
    raise TypeError(
        "table must be an RFMTable, a DataFrame, or a mapping with an 'rfm' DataFrame"
    )


def _as_list(value: Any, name: str, n: int) -> list[Any]:
    if isinstance(value, (list, tuple, np.ndarray, pd.Series, pd.Index)):
        items = list(value)
    else:
        items = [value]
    if len(items) != n:
        raise ValueError(
            f"{name} must have the same length as segment_names "
            f"({len(items)} != {n}); length-1 bounds are not recycled"
        )
    return items


def _is_missing_name(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def rfm_segment(
    table: Any,
    segment_names: Any,
    recency_lower: Any,
    recency_upper: Any,
    frequency_lower: Any,
    frequency_upper: Any,
    monetary_lower: Any,
    monetary_upper: Any,
) -> pd.DataFrame:
    """Assign segment labels to scored customers.

    Rules are applied in order, first match wins, and every range is inclusive
    on both ends.  Customers that no rule claims become ``"Others"``.

    This function applies the boxes you give it.  The Get started guide shows
    the recommended six-segment scheme, which crosses the recency score with
    ``round((frequency + monetary) / 2)``, as a small pandas step on the
    scored table.

    Parameters
    ----------
    table : RFMTable, DataFrame or mapping
        A scored table.  An ``RFMTable`` uses its ``.rfm`` frame.
    segment_names : sequence of str
        Labels, kept as strings (``"1"`` and ``"01"`` are not coerced).
    recency_lower, recency_upper, frequency_lower, frequency_upper, monetary_lower, monetary_upper : sequence
        Inclusive score bounds for each rule.  Each must have exactly one entry
        per segment name; a length mismatch raises ``ValueError`` naming the
        argument (R recycles length-1 bounds, rfmkit does not).

    Returns
    -------
    pandas.DataFrame
        The scored rows with a ``segment`` column in the R column order.

    Examples
    --------
    >>> import pandas as pd
    >>> from rfmkit import load_orders, rfm_table_order, rfm_segment
    >>> orders = load_orders()
    >>> table = rfm_table_order(
    ...     orders[["customer_id", "order_date", "revenue"]],
    ...     "customer_id",
    ...     "order_date",
    ...     "revenue",
    ...     pd.Timestamp("2026-01-01"),
    ... )
    >>> segments = rfm_segment(
    ...     table,
    ...     segment_names=[
    ...         "Champions", "Potential Loyalist", "Loyal Customers",
    ...         "Promising", "New Customers", "Can't Lose Them", "At Risk",
    ...         "Need Attention", "About To Sleep", "Lost",
    ...     ],
    ...     recency_lower=[5, 3, 2, 3, 4, 1, 1, 1, 2, 1],
    ...     recency_upper=[5, 5, 4, 4, 5, 2, 2, 3, 3, 1],
    ...     frequency_lower=[5, 3, 2, 1, 1, 3, 2, 3, 1, 1],
    ...     frequency_upper=[5, 5, 4, 3, 3, 4, 5, 5, 3, 5],
    ...     monetary_lower=[5, 2, 2, 3, 1, 4, 4, 3, 1, 1],
    ...     monetary_upper=[5, 5, 4, 5, 5, 5, 5, 5, 4, 5],
    ... )
    >>> "segment" in segments.columns
    True
    """
    rfm = _rfm_frame(table)
    names = list(segment_names) if isinstance(
        segment_names, (list, tuple, np.ndarray, pd.Series, pd.Index)
    ) else [segment_names]
    n = len(names)
    rec_l = _as_list(recency_lower, "recency_lower", n)
    rec_u = _as_list(recency_upper, "recency_upper", n)
    freq_l = _as_list(frequency_lower, "frequency_lower", n)
    freq_u = _as_list(frequency_upper, "frequency_upper", n)
    mon_l = _as_list(monetary_lower, "monetary_lower", n)
    mon_u = _as_list(monetary_upper, "monetary_upper", n)

    for column in ("recency_score", "frequency_score", "monetary_score"):
        if column not in rfm.columns:
            raise KeyError(f"column not found: {column}")

    out = rfm.copy()
    segment = pd.Series(pd.NA, index=out.index, dtype=object)

    for i in range(n):
        with np.errstate(invalid="ignore"):
            mask = (
                (out["recency_score"] >= rec_l[i])
                & (out["recency_score"] <= rec_u[i])
                & (out["frequency_score"] >= freq_l[i])
                & (out["frequency_score"] <= freq_u[i])
                & (out["monetary_score"] >= mon_l[i])
                & (out["monetary_score"] <= mon_u[i])
                & segment.isna()
            )
        mask = mask.fillna(False).astype(bool)
        if _is_missing_name(names[i]):
            # R assigns NA without consuming the row, so a later rule can
            # still claim it.  Leaving it unassigned has the same effect.
            continue
        segment.loc[mask] = str(names[i])

    segment = segment.fillna("Others")
    out["segment"] = segment

    ordered = [c for c in _SEGMENT_ORDER if c in out.columns]
    rest = [c for c in out.columns if c not in ordered]
    return out[ordered + rest]


def rfm_segment_summary(segments: pd.DataFrame) -> pd.DataFrame:
    """Summarise customers, orders, revenue and average order value by segment.

    The frame only needs ``segment``, ``transaction_count`` and ``amount``, so
    it also accepts a six-segment label column added to the scored table (see
    the Get started guide).

    Parameters
    ----------
    segments : pandas.DataFrame
        Output of :func:`rfm_segment`.

    Returns
    -------
    pandas.DataFrame
        Columns ``segment``, ``customers``, ``orders``, ``revenue`` and
        ``aov`` (rounded to 2 decimal places), sorted by segment as R does.

    Examples
    --------
    >>> import pandas as pd
    >>> from rfmkit import load_orders, rfm_table_order, rfm_segment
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
    >>> rfm_segment_summary(seg).columns.tolist()
    ['segment', 'customers', 'orders', 'revenue', 'aov']
    """
    if not isinstance(segments, pd.DataFrame):
        raise TypeError("segments must be a pandas.DataFrame from rfm_segment()")
    for column in ("segment", "transaction_count", "amount"):
        if column not in segments.columns:
            raise KeyError(f"column not found: {column}")

    if len(segments) == 0:
        return pd.DataFrame(
            {
                "segment": pd.Series(dtype=object),
                "customers": pd.Series(dtype="int64"),
                "orders": pd.Series(dtype="int64"),
                "revenue": pd.Series(dtype="float64"),
                "aov": pd.Series(dtype="float64"),
            }
        )

    grouped = (
        segments.groupby("segment", sort=True, dropna=False)
        .agg(
            customers=("segment", "size"),
            orders=("transaction_count", lambda s: s.sum(skipna=False)),
            revenue=("amount", lambda s: s.sum(skipna=False)),
        )
        .reset_index()
    )
    with np.errstate(divide="ignore", invalid="ignore"):
        grouped["aov"] = r_round2((grouped["revenue"] / grouped["orders"]).to_numpy())
    return grouped[["segment", "customers", "orders", "revenue", "aov"]]
