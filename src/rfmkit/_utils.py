"""Internal validation and binning helpers for rfmkit.

The scoring rules here are a direct port of R ``rfm`` 0.5.1.  In particular
the automatic cut points are type-7 sample quantiles and the interval index is
``findInterval()``: automatic bins are right-closed, custom breaks are
lower-inclusive.  ``pandas.qcut`` is never used because it cannot represent the
empty bins that ties produce.
"""

from __future__ import annotations

import datetime as _dt
import math
import numbers
import warnings
from typing import Any

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Bin specifications
# ---------------------------------------------------------------------------


def normalize_bins(value: Any, name: str) -> tuple[str, Any]:
    """Validate one ``*_bins`` argument.

    A scalar means "this many automatic bins".  A sequence of two or more
    numbers means "these custom break points".  A one-item sequence is
    rejected because it cannot clearly mean either.

    Returns
    -------
    (kind, spec)
        ``kind`` is ``"auto"`` or ``"custom"``; ``spec`` is an int for
        automatic bins or a float64 array of break points for custom bins.
    """
    if isinstance(value, (bool, np.bool_)):
        raise TypeError(f"{name} must be a whole number >= 1 or a sequence of break points")

    if isinstance(value, numbers.Integral):
        n = int(value)
        if n < 1:
            raise ValueError(f"{name} must be a whole number >= 1")
        return "auto", n

    if isinstance(value, numbers.Real):
        n = float(value)
        if not math.isfinite(n) or n != math.floor(n) or n < 1:
            raise ValueError(f"{name} must be a whole number >= 1")
        return "auto", int(n)

    if isinstance(value, (list, tuple, np.ndarray, pd.Series, pd.Index)):
        items = list(value)
        if len(items) == 0:
            raise ValueError(
                f"{name} must be a whole number >= 1 or a sequence of at least "
                "2 break points"
            )
        if len(items) == 1:
            raise ValueError(
                f"{name} cannot be a one-item sequence: use a whole number for "
                "a bin count or at least 2 numbers for custom break points"
            )
        breaks: list[float] = []
        for item in items:
            if isinstance(item, (bool, np.bool_)) or not isinstance(item, numbers.Real):
                raise TypeError(f"{name} break points must be numbers")
            val = float(item)
            if not math.isfinite(val):
                raise ValueError(f"{name} break points must not contain NaN or infinity")
            breaks.append(val)
        arr = np.asarray(breaks, dtype=np.float64)
        if np.any(np.diff(arr) < 0):
            raise ValueError(f"{name} break points must be sorted in non-decreasing order")
        return "custom", arr

    raise TypeError(f"{name} must be a whole number >= 1 or a sequence of break points")


def keep_bins_as_given(value: Any) -> Any:
    """Return an input bin specification in a form that is safe to store."""
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, pd.Series):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    return value


# ---------------------------------------------------------------------------
# Dates
# ---------------------------------------------------------------------------


def as_analysis_date(value: Any) -> pd.Timestamp:
    """Validate ``analysis_date`` and return a normalised ``Timestamp``.

    R accepts only a ``Date``; a character date fails inside ``-.Date``.  The
    same rule is kept: text is an error, named after the argument.
    """
    if value is None:
        raise TypeError("analysis_date must be a date, not None")
    if isinstance(value, (str, bytes)):
        raise TypeError(
            "analysis_date must be a date (datetime.date, datetime.datetime, "
            "pandas.Timestamp or numpy.datetime64), not a string"
        )
    if isinstance(value, pd.Timestamp):
        ts = value
    elif isinstance(value, np.datetime64):
        ts = pd.Timestamp(value)
    elif isinstance(value, (_dt.datetime, _dt.date)):
        ts = pd.Timestamp(value)
    else:
        raise TypeError(
            "analysis_date must be a date (datetime.date, datetime.datetime, "
            "pandas.Timestamp or numpy.datetime64)"
        )
    if pd.isna(ts):
        raise ValueError("analysis_date must not be NaT")
    if ts.tzinfo is not None:
        raise TypeError("analysis_date must be timezone-naive")
    return ts.normalize()


def _is_date_object(value: Any) -> bool:
    return isinstance(value, (_dt.date, _dt.datetime, np.datetime64, pd.Timestamp))


def date_column(series: pd.Series, name: str) -> pd.Series:
    """Validate a date column and return a normalised datetime Series.

    A timezone-aware column or a column with a time-of-day component is
    rejected.  R silently computes nonsense for a ``POSIXct`` column; rfmkit
    raises a ``TypeError`` that names the argument instead (API difference Q6).
    """
    if isinstance(series.dtype, pd.DatetimeTZDtype):
        raise TypeError(f"{name} must be a date column without a timezone")
    if not pd.api.types.is_datetime64_any_dtype(series.dtype):
        non_null = series.dropna()
        if len(non_null) == 0:
            return pd.to_datetime(series, errors="coerce").dt.normalize()
        if not all(_is_date_object(v) for v in non_null):
            raise TypeError(
                f"{name} must be a date column (datetime64 or datetime.date values)"
            )
        converted = pd.to_datetime(series, errors="coerce")
        if converted.isna().sum() < series.isna().sum():
            raise TypeError(
                f"{name} must be a date column (datetime64 or datetime.date values)"
            )
    else:
        converted = pd.to_datetime(series, errors="coerce")

    non_null_converted = converted.dropna()
    if len(non_null_converted) > 0:
        if (non_null_converted != non_null_converted.dt.normalize()).any():
            raise TypeError(
                f"{name} must be a date column without a time component; "
                "got a date-time column"
            )
    return converted.dt.normalize()


def days_between(analysis_date: pd.Timestamp, dates: pd.Series) -> pd.Series:
    """Calendar-day difference as float days, with NaT becoming NaN."""
    delta = analysis_date - dates
    return delta.dt.total_seconds() / 86400.0


def integer_days(values: pd.Series | Any, name: str = "recency_days") -> pd.Series:
    """Return whole day counts as ``int64`` or nullable ``Int64``.

    Missing values stay missing.  Fractional day counts raise ``ValueError``
    naming ``name`` because the public column is an integer column.
    """
    series = values if isinstance(values, pd.Series) else pd.Series(values)
    array = series.to_numpy(dtype=float, na_value=np.nan)
    non_null = array[~np.isnan(array)]
    if np.any(non_null != np.floor(non_null)):
        raise ValueError(
            f"{name} must contain whole days; got a fractional day count"
        )
    if np.isnan(array).any():
        return pd.Series(pd.array(array, dtype="Int64"), index=series.index)
    return pd.Series(array.astype(np.int64), index=series.index)


# ---------------------------------------------------------------------------
# Numeric input checks
# ---------------------------------------------------------------------------


def require_numeric(series: pd.Series, name: str) -> None:
    """Raise a ``TypeError`` naming ``name`` when a column is not numeric."""
    if pd.api.types.is_bool_dtype(series.dtype) or not pd.api.types.is_numeric_dtype(
        series.dtype
    ):
        raise TypeError(f"{name} must be a numeric column")


def integer_counts(series: pd.Series, name: str) -> pd.Series:
    """Validate a count column and return int64 (API difference Q15/Q16).

    Fractional values fail up front with a message naming the argument.  Null
    values are preserved as a nullable ``Int64`` column so that ``NA`` behaves
    like R; every other value is checked against the int64 range.
    """
    require_numeric(series, name)
    values = series.to_numpy(dtype=float, na_value=np.nan)
    non_null = values[~np.isnan(values)]
    if np.any(non_null != np.floor(non_null)):
        raise ValueError(f"{name} must contain whole numbers (transaction counts)")
    limit = np.iinfo(np.int64)
    if pd.api.types.is_integer_dtype(series.dtype):
        if any(int(v) > limit.max or int(v) < limit.min for v in series.dropna()):
            raise ValueError(f"{name} values must fit in a 64-bit integer")
    else:
        if np.any(non_null >= 2.0**63) or np.any(non_null < -(2.0**63)):
            raise ValueError(f"{name} values must fit in a 64-bit integer")
    if np.isnan(values).any():
        return pd.Series(pd.array(values, dtype="Int64"), index=series.index)
    return pd.Series(values.astype(np.int64), index=series.index)


# ---------------------------------------------------------------------------
# Rounding
# ---------------------------------------------------------------------------


def r_round2(values: Any) -> np.ndarray:
    """Round to two decimals exactly as R 4.x ``round(x, 2)``.

    R picks the nearer of the two representable two-decimal candidates; on an
    exact tie it takes the upper candidate when the scaled integer is odd and
    the lower one otherwise.  The arithmetic is deliberately done in binary
    doubles, exactly as R's ``fround()`` does, so values such as ``133.975``
    land where R puts them.  This is neither numpy/pandas ``round`` nor
    Python's built-in ``round``; both disagree with R on values such as
    ``2.675`` and ``1.115``.  NaN and +/-inf pass through unchanged.
    """
    arr = np.asarray(values, dtype=np.float64)
    flat = arr.reshape(-1)
    out = flat.copy()
    for index in np.flatnonzero(np.isfinite(flat)):
        out[index] = _r_round2_scalar(float(flat[index]))
    return out.reshape(arr.shape)


def _r_round2_scalar(value: float) -> float:
    """The scalar R ``fround(value, 2)`` step used by :func:`r_round2`."""
    sign = -1.0 if value < 0.0 else 1.0
    x = abs(value)
    scaled = x * 100.0
    lower_index = math.floor(scaled)
    lower = lower_index / 100.0
    upper = math.ceil(scaled) / 100.0
    du = upper - x
    dd = x - lower
    if du < dd or (math.fmod(lower_index, 2.0) == 1.0 and du == dd):
        return sign * upper
    return sign * lower


# ---------------------------------------------------------------------------
# Binning
# ---------------------------------------------------------------------------


def quantile_breaks(values: np.ndarray, n_bins: int) -> np.ndarray:
    """Type-7 sample quantiles at ``k / n_bins`` (R ``quantile()`` default)."""
    probs = np.arange(1, n_bins, dtype=np.float64) / n_bins
    return np.quantile(values, probs, method="linear")


def bin_index(
    values: np.ndarray,
    breaks: np.ndarray,
    automatic: bool,
    column: str,
) -> np.ndarray:
    """R ``findInterval()`` index (0-based interval number).

    Automatic bins use ``side="left"`` (right-closed intervals, a value on a
    cut point stays low).  Custom bins use ``side="right"`` (lower-inclusive,
    a value on a break enters the next interval).  NaN is masked to NaN so the
    caller can produce an ``NA`` score, as R does with custom breaks.
    """
    arr = np.asarray(values, dtype=np.float64)
    if automatic and np.isnan(arr).any():
        raise ValueError(
            f"missing values and NaN's are not allowed in {column} when "
            "automatic bins are used (na.rm is FALSE in R)"
        )
    if automatic:
        return np.searchsorted(breaks, arr, side="left").astype(np.float64)
    idx = np.searchsorted(breaks, arr, side="right").astype(np.float64)
    idx[np.isnan(arr)] = np.nan
    return idx


def dimension_breaks(
    values: pd.Series,
    spec: tuple[str, Any],
) -> tuple[np.ndarray, int, bool]:
    """Return ``(breaks, n_intervals, automatic)`` for one dimension."""
    kind, detail = spec
    automatic = kind == "auto"
    arr = values.to_numpy(dtype=np.float64, na_value=np.nan)
    if automatic:
        if np.isnan(arr).any():
            # Let bin_index raise the same, consistent message.
            return np.asarray([], dtype=np.float64), int(detail), True
        breaks = quantile_breaks(arr, int(detail))
        return breaks, int(detail), True
    breaks = np.asarray(detail, dtype=np.float64)
    return breaks, len(breaks) + 1, False


def threshold_bounds(
    values: pd.Series,
    breaks: np.ndarray,
    automatic: bool,
) -> tuple[np.ndarray, np.ndarray]:
    """Build the display-only lower/upper bounds, exactly as R does."""
    if len(values) == 0:
        return np.asarray([], dtype=np.float64), np.asarray([], dtype=np.float64)
    arr = values.to_numpy(dtype=np.float64, na_value=np.nan)
    if len(arr) == 0:
        return np.asarray([], dtype=np.float64), np.asarray([], dtype=np.float64)
    lower_min = np.min(arr)
    upper_max = np.max(arr)
    if automatic:
        lower = np.concatenate(([lower_min], breaks))
        upper = np.concatenate((breaks, [upper_max]))
    else:
        lower = np.concatenate(([lower_min], breaks))
        upper = np.concatenate((breaks, [upper_max + 1.0]))
    return lower, upper


def pad_arrays(arrays: list[np.ndarray]) -> list[np.ndarray]:
    """NaN-pad threshold arrays to the longest dimension (R #113)."""
    n = max((len(a) for a in arrays), default=0)
    padded: list[np.ndarray] = []
    for arr in arrays:
        arr = np.asarray(arr, dtype=np.float64)
        if len(arr) < n:
            arr = np.concatenate((arr, np.full(n - len(arr), np.nan)))
        padded.append(arr)
    return padded


# ---------------------------------------------------------------------------
# Warnings
# ---------------------------------------------------------------------------


def warn_dropped_metadata(columns: list[str]) -> None:
    """Emit the same message R emits for varying metadata columns."""
    if columns:
        warnings.warn(
            "Dropping columns that vary within a customer: " + ", ".join(columns),
            UserWarning,
            stacklevel=3,
        )
