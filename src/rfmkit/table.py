"""RFM scoring: orders to customers, and customer-level input.

Ported from R ``rfm`` 0.5.1 (``rfm_table_order()`` and
``rfm_table_customer()``).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from . import _utils


@dataclass(frozen=True)
class RFMTable:
    """The result of an RFM scoring call.

    Attributes
    ----------
    rfm : pandas.DataFrame
        One row per customer with ``customer_id``, ``recency_days``,
        ``transaction_count``, ``amount``, the three component scores and
        ``rfm_score``.  ``recency_days``, the counts and the scores are
        integers: ``int64`` when every value is present and pandas nullable
        ``Int64`` when any value is missing.  The order path can also carry
        constant extra columns.
    threshold : pandas.DataFrame
        Display-only interval bounds (``*_lower`` and ``*_upper``), NaN-padded
        to the longest dimension.
    analysis_date : pandas.Timestamp
        The analysis date, stored as given.
    recency_bins, frequency_bins, monetary_bins : int or list
        The bin specifications, stored as given.

    Examples
    --------
    >>> import pandas as pd
    >>> from rfmkit import load_orders, rfm_table_order
    >>> orders = load_orders()
    >>> table = rfm_table_order(
    ...     orders[["customer_id", "order_date", "revenue"]],
    ...     "customer_id",
    ...     "order_date",
    ...     "revenue",
    ...     pd.Timestamp("2026-01-01"),
    ... )
    >>> list(table.rfm.columns)[:4]
    ['customer_id', 'recency_days', 'transaction_count', 'amount']
    """

    rfm: pd.DataFrame
    threshold: pd.DataFrame
    analysis_date: pd.Timestamp
    recency_bins: Any
    frequency_bins: Any
    monetary_bins: Any


_CORE_COLUMNS = [
    "customer_id",
    "recency_days",
    "transaction_count",
    "amount",
    "recency_score",
    "frequency_score",
    "monetary_score",
    "rfm_score",
]

_THRESHOLD_COLUMNS = [
    "recency_lower",
    "recency_upper",
    "frequency_lower",
    "frequency_upper",
    "monetary_lower",
    "monetary_upper",
]


def _require_columns(data: pd.DataFrame, columns: list[str]) -> None:
    missing = [c for c in columns if c not in data.columns]
    if missing:
        raise KeyError("column(s) not found: " + ", ".join(missing))


def empty_table(
    analysis_date: pd.Timestamp,
    recency_bins: Any,
    frequency_bins: Any,
    monetary_bins: Any,
) -> RFMTable:
    """Return the zero-row table required when the input has no rows (Q13)."""
    rfm = pd.DataFrame(
        {
            "customer_id": pd.Series(dtype=object),
            "recency_days": pd.Series(dtype="int64"),
            "transaction_count": pd.Series(dtype="int64"),
            "amount": pd.Series(dtype="float64"),
            "recency_score": pd.Series(dtype="int64"),
            "frequency_score": pd.Series(dtype="int64"),
            "monetary_score": pd.Series(dtype="int64"),
            "rfm_score": pd.Series(dtype="int64"),
        }
    )
    threshold = pd.DataFrame(
        {name: pd.Series(dtype="float64") for name in _THRESHOLD_COLUMNS}
    )
    return RFMTable(
        rfm=rfm,
        threshold=threshold,
        analysis_date=analysis_date,
        recency_bins=recency_bins,
        frequency_bins=frequency_bins,
        monetary_bins=monetary_bins,
    )


def _score(
    core: pd.DataFrame,
    recency_spec: tuple[str, Any],
    frequency_spec: tuple[str, Any],
    monetary_spec: tuple[str, Any],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Score a normalised core frame and build its threshold table."""
    result = core.copy()

    rec_breaks, rec_n, rec_auto = _utils.dimension_breaks(
        core["recency_days"], recency_spec
    )
    rec_idx = _utils.bin_index(
        core["recency_days"].to_numpy(dtype=np.float64, na_value=np.nan),
        rec_breaks,
        rec_auto,
        "recency_days",
    )
    rec_score = rec_n - rec_idx

    freq_breaks, freq_n, freq_auto = _utils.dimension_breaks(
        core["transaction_count"], frequency_spec
    )
    freq_idx = _utils.bin_index(
        core["transaction_count"].to_numpy(dtype=np.float64, na_value=np.nan),
        freq_breaks,
        freq_auto,
        "transaction_count",
    )
    freq_score = freq_idx + 1.0

    mon_breaks, mon_n, mon_auto = _utils.dimension_breaks(
        core["amount"], monetary_spec
    )
    mon_idx = _utils.bin_index(
        core["amount"].to_numpy(dtype=np.float64, na_value=np.nan),
        mon_breaks,
        mon_auto,
        "amount",
    )
    mon_score = mon_idx + 1.0

    def score_series(values: np.ndarray) -> pd.Series:
        if np.isnan(values).any():
            return pd.Series(
                pd.array(np.where(np.isnan(values), None, values), dtype="Int64"),
                index=core.index,
            )
        return pd.Series(values.astype(np.int64), index=core.index)

    result["recency_score"] = score_series(rec_score)
    result["frequency_score"] = score_series(freq_score)
    result["monetary_score"] = score_series(mon_score)
    if core["transaction_count"].isna().any():
        result["transaction_count"] = pd.Series(
            pd.array(core["transaction_count"], dtype="Int64"), index=core.index
        )
    else:
        result["transaction_count"] = core["transaction_count"].astype("int64")
    rfm_score = rec_score * 100.0 + freq_score * 10.0 + mon_score
    result["rfm_score"] = score_series(rfm_score)

    rec_lower, rec_upper = _utils.threshold_bounds(
        core["recency_days"], rec_breaks, rec_auto
    )
    freq_lower, freq_upper = _utils.threshold_bounds(
        core["transaction_count"], freq_breaks, freq_auto
    )
    mon_lower, mon_upper = _utils.threshold_bounds(
        core["amount"], mon_breaks, mon_auto
    )
    padded = _utils.pad_arrays(
        [rec_lower, freq_lower, mon_lower, rec_upper, freq_upper, mon_upper]
    )
    threshold = pd.DataFrame(
        {
            "recency_lower": padded[0],
            "recency_upper": padded[3],
            "frequency_lower": padded[1],
            "frequency_upper": padded[4],
            "monetary_lower": padded[2],
            "monetary_upper": padded[5],
        }
    )

    result = result[_CORE_COLUMNS + [c for c in result.columns if c not in _CORE_COLUMNS]]
    return result, threshold


def _metadata_constant(
    data: pd.DataFrame,
    customer_id: str,
    exclude: list[str],
) -> pd.DataFrame | None:
    """Keep extra order-path columns that are constant within a customer (Q8)."""
    extra = [
        c for c in data.columns if c != customer_id and c not in exclude
    ]
    if not extra:
        return None

    grouped = data.groupby(customer_id, sort=False, dropna=False, observed=True)
    nunique = grouped[extra].nunique(dropna=True)
    varying = [c for c in extra if bool((nunique[c] > 1).any())]
    _utils.warn_dropped_metadata(varying)
    kept = [c for c in extra if c not in varying]
    if not kept:
        return None

    def first_non_null(series: pd.Series) -> Any:
        non_null = series.dropna()
        if len(non_null) == 0:
            return pd.NA
        return non_null.iloc[0]

    meta = (
        data[[customer_id] + kept]
        .groupby(customer_id, sort=False, dropna=False, observed=True)
        .agg(first_non_null)
        .reset_index()
        .rename(columns={customer_id: "customer_id"})
    )
    collisions = [
        c for c in meta.columns if c != "customer_id" and c in _CORE_COLUMNS
    ]
    if collisions:
        meta = meta.drop(columns=collisions)
    return meta


def rfm_table_order(
    data: pd.DataFrame,
    customer_id: str,
    order_date: str,
    revenue: str,
    analysis_date: Any,
    recency_bins: Any = 5,
    frequency_bins: Any = 5,
    monetary_bins: Any = 5,
) -> RFMTable:
    """Build an RFM table from one row per order.

    Parameters
    ----------
    data : pandas.DataFrame
        Transaction-level data.
    customer_id, order_date, revenue : str
        Column names.  ``order_date`` must be a date column; a date-time column
        is rejected (API difference Q6).
    analysis_date : datetime.date, datetime.datetime or pandas.Timestamp
        The as-of date.  Text is an error, as in R.
    recency_bins, frequency_bins, monetary_bins : int or sequence of float
        A whole number means automatic bins; two or more numbers are custom
        break points (lower-inclusive).

    Returns
    -------
    RFMTable

    Examples
    --------
    >>> import pandas as pd
    >>> from rfmkit import load_orders, rfm_table_order
    >>> orders = load_orders()
    >>> table = rfm_table_order(
    ...     orders[["customer_id", "order_date", "revenue"]],
    ...     "customer_id",
    ...     "order_date",
    ...     "revenue",
    ...     pd.Timestamp("2026-01-01"),
    ... )
    >>> table.rfm.shape[0] == orders["customer_id"].nunique()
    True
    """
    if not isinstance(data, pd.DataFrame):
        raise TypeError("data must be a pandas.DataFrame")
    _require_columns(data, [customer_id, order_date, revenue])

    ad = _utils.as_analysis_date(analysis_date)
    rec_spec = _utils.normalize_bins(recency_bins, "recency_bins")
    freq_spec = _utils.normalize_bins(frequency_bins, "frequency_bins")
    mon_spec = _utils.normalize_bins(monetary_bins, "monetary_bins")

    if len(data) == 0:
        return empty_table(
            ad,
            _utils.keep_bins_as_given(recency_bins),
            _utils.keep_bins_as_given(frequency_bins),
            _utils.keep_bins_as_given(monetary_bins),
        )

    dates = _utils.date_column(data[order_date], order_date)
    _utils.require_numeric(data[revenue], revenue)

    work = pd.DataFrame(
        {
            customer_id: data[customer_id],
            "__date__": dates,
            revenue: data[revenue],
        }
    )

    grouped = work.groupby(customer_id, sort=True, dropna=False, observed=True)
    agg = grouped.agg(
        date_most_recent=("__date__", lambda s: s.max(skipna=False)),
        amount=(revenue, lambda s: s.sum(skipna=False)),
        transaction_count=(revenue, "size"),
    ).reset_index()

    recency = _utils.days_between(ad, agg["date_most_recent"])
    core = pd.DataFrame(
        {
            "customer_id": agg[customer_id],
            "recency_days": _utils.integer_days(recency, "recency_days"),
            "transaction_count": pd.Series(
                agg["transaction_count"].to_numpy(dtype=np.int64), dtype="int64"
            ),
            "amount": agg["amount"],
        }
    )

    meta = _metadata_constant(data, customer_id, [order_date, revenue])
    if meta is not None:
        core = core.merge(meta, on="customer_id", how="left", sort=False)

    rfm, threshold = _score(core, rec_spec, freq_spec, mon_spec)
    return RFMTable(
        rfm=rfm,
        threshold=threshold,
        analysis_date=ad,
        recency_bins=_utils.keep_bins_as_given(recency_bins),
        frequency_bins=_utils.keep_bins_as_given(frequency_bins),
        monetary_bins=_utils.keep_bins_as_given(monetary_bins),
    )


def _check_duplicate_ids(data: pd.DataFrame, customer_id: str) -> None:
    ids = data[customer_id]
    duplicated = ids[ids.duplicated(keep=False)]
    if len(duplicated) == 0:
        return
    if duplicated.isna().all():
        raise ValueError(
            "Customer IDs contain more than one missing value (NA); give each "
            "customer a non-missing ID."
        )
    raise ValueError(
        "Duplicated customer IDs: customer-level input must have one row per customer."
    )


def rfm_table_customer(
    data: pd.DataFrame,
    customer_id: str,
    n_transactions: str,
    recency: str,
    total_revenue: str,
    analysis_date: Any,
    recency_bins: Any = 5,
    frequency_bins: Any = 5,
    monetary_bins: Any = 5,
) -> RFMTable:
    """Build an RFM table from one row per customer.

    Parameters
    ----------
    data : pandas.DataFrame
        Customer-level data, one row per customer.
    customer_id, n_transactions, recency, total_revenue : str
        Column names.  ``recency`` may be a day count or a date column.
    analysis_date : datetime.date, datetime.datetime or pandas.Timestamp
        The as-of date, used only when ``recency`` is a date column.
    recency_bins, frequency_bins, monetary_bins : int or sequence of float
        A whole number means automatic bins; two or more numbers are custom
        break points (lower-inclusive).

    Returns
    -------
    RFMTable

    Examples
    --------
    >>> import pandas as pd
    >>> from rfmkit import rfm_table_customer
    >>> customers = pd.DataFrame({
    ...     "id": ["a", "b", "c"],
    ...     "orders": [1, 2, 3],
    ...     "days": [30, 20, 10],
    ...     "revenue": [10.0, 20.0, 30.0],
    ... })
    >>> table = rfm_table_customer(
    ...     customers, "id", "orders", "days", "revenue", pd.Timestamp("2026-01-01")
    ... )
    >>> table.rfm["recency_score"].tolist()
    [1, 3, 5]
    >>> table.rfm["rfm_score"].tolist()
    [111, 333, 555]
    """
    if not isinstance(data, pd.DataFrame):
        raise TypeError("data must be a pandas.DataFrame")
    _require_columns(
        data, [customer_id, n_transactions, recency, total_revenue]
    )

    ad = _utils.as_analysis_date(analysis_date)
    rec_spec = _utils.normalize_bins(recency_bins, "recency_bins")
    freq_spec = _utils.normalize_bins(frequency_bins, "frequency_bins")
    mon_spec = _utils.normalize_bins(monetary_bins, "monetary_bins")

    if len(data) == 0:
        return empty_table(
            ad,
            _utils.keep_bins_as_given(recency_bins),
            _utils.keep_bins_as_given(frequency_bins),
            _utils.keep_bins_as_given(monetary_bins),
        )

    _check_duplicate_ids(data, customer_id)
    _utils.require_numeric(data[total_revenue], total_revenue)
    counts = _utils.integer_counts(data[n_transactions], n_transactions)

    recency_series = data[recency]
    extra_recency_date: str | None = None
    if pd.api.types.is_numeric_dtype(recency_series.dtype):
        _utils.require_numeric(recency_series, recency)
        recency_days = _utils.integer_days(recency_series, "recency_days")
    else:
        dates = _utils.date_column(recency_series, recency)
        recency_days = _utils.integer_days(
            _utils.days_between(ad, dates), "recency_days"
        )
        extra_recency_date = recency

    core = pd.DataFrame(
        {
            "customer_id": data[customer_id].to_numpy(),
            "recency_days": recency_days.set_axis(data.index),
            "transaction_count": counts.to_numpy(dtype="float64", na_value=np.nan),
            "amount": np.asarray(data[total_revenue]),
        },
        index=data.index,
    )
    if pd.api.types.is_integer_dtype(data[total_revenue].dtype):
        core["amount"] = core["amount"].astype("int64")

    rfm, threshold = _score(core, rec_spec, freq_spec, mon_spec)
    # R keeps the source date column as a trailing extra column on the
    # customer/date path (it is dropped only from the day-count branch).
    if extra_recency_date is not None and extra_recency_date not in rfm.columns:
        rfm[extra_recency_date] = data[extra_recency_date]
    return RFMTable(
        rfm=rfm,
        threshold=threshold,
        analysis_date=ad,
        recency_bins=_utils.keep_bins_as_given(recency_bins),
        frequency_bins=_utils.keep_bins_as_given(frequency_bins),
        monetary_bins=_utils.keep_bins_as_given(monetary_bins),
    )
