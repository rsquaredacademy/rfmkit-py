"""Validation and defensive-branch tests (keeps coverage high)."""

from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
import pytest

from rfmkit import (
    rfm_plot_segment_summary,
    rfm_segment,
    rfm_segment_summary,
    rfm_table_customer,
    rfm_table_order,
)


def _customers(counts=(1, 2, 3)):
    n = len(counts)
    return pd.DataFrame(
        {
            "id": [f"c{i}" for i in range(n)],
            "orders": list(counts),
            "days": list(range(1, n + 1)),
            "revenue": [float(10 + i) for i in range(n)],
        }
    )


def _orders():
    return pd.DataFrame(
        {
            "id": ["a", "b"],
            "date": pd.to_datetime(["2026-01-01", "2026-01-02"]),
            "revenue": [10.0, 20.0],
        }
    )


def test_bins_accept_integral_float_and_numpy_scalar():
    data = _customers()
    for value in (5.0, np.int64(5), np.array([2, 3]), pd.Series([2, 3])):
        table = rfm_table_customer(
            data,
            "id",
            "orders",
            "days",
            "revenue",
            dt.date(2026, 1, 10),
            recency_bins=value,
        )
        assert len(table.rfm) == 3


def test_bins_reject_bool_empty_bad_break_and_bad_type():
    data = _customers()
    for value in (True, [], ["a", "b"], [2, np.nan], {"a": 1}):
        with pytest.raises((TypeError, ValueError), match="recency_bins"):
            rfm_table_customer(
                data,
                "id",
                "orders",
                "days",
                "revenue",
                dt.date(2026, 1, 10),
                recency_bins=value,
            )


def test_analysis_date_variants():
    data = _customers()
    expect_ok = (
        np.datetime64("2026-01-10"),
        pd.Timestamp("2026-01-10 13:45"),
        dt.datetime(2026, 1, 10, 8, 30),
    )
    for value in expect_ok:
        table = rfm_table_customer(
            data, "id", "orders", "days", "revenue", value
        )
        assert table.analysis_date == pd.Timestamp("2026-01-10")

    for value, error in (
        (None, TypeError),
        ((2026, 1, 10), TypeError),
        (pd.NaT, ValueError),
        (pd.Timestamp("2026-01-10", tz="UTC"), TypeError),
    ):
        with pytest.raises(error, match="analysis_date"):
            rfm_table_customer(
                data, "id", "orders", "days", "revenue", value
            )


def test_object_date_column_is_accepted():
    data = pd.DataFrame(
        {
            "id": ["a", "b"],
            "orders": [1, 2],
            "last_seen": [dt.date(2026, 1, 9), dt.date(2026, 1, 8)],
            "revenue": [10.0, 20.0],
        }
    )
    table = rfm_table_customer(
        data, "id", "orders", "last_seen", "revenue", dt.date(2026, 1, 10)
    )
    assert table.rfm["recency_days"].tolist() == [1, 2]


def test_text_date_column_is_rejected():
    data = _customers()
    data["last_seen"] = ["2026-01-01", "2026-01-02", "2026-01-03"]
    with pytest.raises(TypeError, match="last_seen"):
        rfm_table_customer(
            data, "id", "orders", "last_seen", "revenue", dt.date(2026, 1, 10)
        )


def test_non_numeric_revenue_is_rejected():
    data = _customers()
    data["revenue"] = ["a", "b", "c"]
    with pytest.raises(TypeError, match="revenue"):
        rfm_table_customer(
            data, "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
        )
    with pytest.raises(TypeError, match="revenue"):
        rfm_table_order(
            _orders().assign(revenue=["a", "b"]),
            "id",
            "date",
            "revenue",
            dt.date(2026, 1, 10),
        )


def test_integer_count_out_of_range_and_null():
    data = _customers()
    bad = data.copy()
    bad["orders"] = pd.Series([2**63, 1, 2], dtype="uint64")
    with pytest.raises(ValueError, match="orders"):
        rfm_table_customer(
            bad, "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
        )

    with_null = data.copy()
    with_null["orders"] = pd.Series([1.0, np.nan, 3.0])
    table = rfm_table_customer(
        with_null,
        "id",
        "orders",
        "days",
        "revenue",
        dt.date(2026, 1, 10),
        frequency_bins=[2, 3],
    )
    assert str(table.rfm["transaction_count"].dtype) == "Int64"
    assert table.rfm["transaction_count"].isna().sum() == 1


def test_missing_recency_is_nullable_integer():
    data = _customers()
    with_null = data.copy()
    with_null["days"] = pd.Series([1.0, np.nan, 3.0])
    table = rfm_table_customer(
        with_null,
        "id",
        "orders",
        "days",
        "revenue",
        dt.date(2026, 1, 10),
        recency_bins=[2, 3],
    )
    assert str(table.rfm["recency_days"].dtype) == "Int64"
    assert table.rfm["recency_days"].isna().sum() == 1


def test_fractional_recency_is_rejected():
    data = _customers()
    data["days"] = pd.Series([1.5, 2.0, 3.0])
    with pytest.raises(ValueError, match="whole days"):
        rfm_table_customer(
            data, "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
        )


def test_missing_columns_name_the_column():
    with pytest.raises(KeyError, match="revenue"):
        rfm_table_order(
            _orders().drop(columns="revenue"),
            "id",
            "date",
            "revenue",
            dt.date(2026, 1, 10),
        )
    with pytest.raises(KeyError, match="revenue"):
        rfm_table_customer(
            _customers().drop(columns="revenue"),
            "id",
            "orders",
            "days",
            "revenue",
            dt.date(2026, 1, 10),
        )


def test_data_must_be_a_dataframe():
    with pytest.raises(TypeError, match="DataFrame"):
        rfm_table_order(
            "not a frame", "id", "date", "revenue", dt.date(2026, 1, 10)
        )
    with pytest.raises(TypeError, match="DataFrame"):
        rfm_table_customer(
            "not a frame", "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
        )


def test_all_na_duplicate_ids_get_the_na_message():
    data = _customers((1, 2))
    data["id"] = [None, None]
    with pytest.raises(ValueError, match="missing value"):
        rfm_table_customer(
            data, "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
        )


def test_metadata_column_colliding_with_core_is_dropped():
    data = _orders()
    data["amount"] = 1.0
    table = rfm_table_order(
        data, "id", "date", "revenue", dt.date(2026, 1, 10)
    )
    assert len(table.rfm.columns) == 8


def test_segment_argument_validation():
    data = _customers()
    table = rfm_table_customer(
        data, "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
    )
    with pytest.raises(TypeError, match="RFMTable"):
        rfm_segment(42, ["A"], [1], [5], [1], [5], [1], [5])
    with pytest.raises(ValueError, match="recency_lower"):
        rfm_segment(table, ["A", "B"], [1, 2, 3], [5], [1], [5], [1], [5])
    with pytest.raises(KeyError, match="recency_score"):
        rfm_segment(
            table.rfm.drop(columns="recency_score"),
            ["A"], [1], [5], [1], [5], [1], [5],
        )


def test_segment_scalar_bounds_are_not_broadcast():
    data = _customers()
    table = rfm_table_customer(
        data, "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
    )
    with pytest.raises(ValueError, match="recency_lower"):
        rfm_segment(table, ["A", "B"], 1, 5, 1, 5, 1, 5)


def test_missing_segment_names_leave_rows_for_later_rules():
    data = _customers()
    table = rfm_table_customer(
        data, "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
    )
    result = rfm_segment(table, [None, "All"], [1, 1], [5, 5], [1, 1], [5, 5], [1, 1], [5, 5])
    assert set(result["segment"]) == {"All"}

    only_missing = rfm_segment(table, [None], [1], [5], [1], [5], [1], [5])
    assert set(only_missing["segment"]) == {"Others"}

    nan_name = rfm_segment(table, [np.nan], [1], [5], [1], [5], [1], [5])
    assert set(nan_name["segment"]) == {"Others"}


def test_summary_argument_validation():
    with pytest.raises(TypeError, match="DataFrame"):
        rfm_segment_summary("nope")
    empty = pd.DataFrame({"segment": ["A"]})
    with pytest.raises(KeyError, match="transaction_count"):
        rfm_segment_summary(empty)


def test_plot_argument_validation():
    summary = pd.DataFrame(
        {"segment": ["A"], "customers": [1], "orders": [1], "revenue": [1.0], "aov": [1.0]}
    )
    with pytest.raises(TypeError, match="DataFrame"):
        rfm_plot_segment_summary("nope")
    with pytest.raises(KeyError, match="customers"):
        rfm_plot_segment_summary(summary.drop(columns="customers"))


def test_plot_negative_and_null_values():
    import matplotlib.pyplot as plt

    negative = pd.DataFrame(
        {
            "segment": ["A", "B"],
            "customers": [-5, -10],
            "orders": [1, 2],
            "revenue": [-10.0, -20.0],
            "aov": [-5.0, -10.0],
        }
    )
    ax = rfm_plot_segment_summary(negative, metric="revenue")
    assert len(ax.patches) == 2
    plt.close(ax.figure)

    with_null = negative.assign(customers=[np.nan, 2])
    ax = rfm_plot_segment_summary(with_null, metric="customers")
    assert len(ax.patches) == 2
    plt.close(ax.figure)

    ax = rfm_plot_segment_summary(with_null, metric="customers", flip=True)
    assert len(ax.patches) == 2
    plt.close(ax.figure)
