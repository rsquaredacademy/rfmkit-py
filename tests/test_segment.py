"""Tests for rfm_segment and rfm_segment_summary."""

from __future__ import annotations

import datetime as dt

import pandas as pd
import pytest

from rfmkit import (
    RFMTable,
    rfm_segment,
    rfm_segment_summary,
    rfm_table_customer,
)


@pytest.fixture()
def scored():
    data = pd.DataFrame(
        {
            "id": list("abcdef"),
            "orders": [1, 1, 1, 1, 2, 2],
            "days": [1] * 6,
            "revenue": [1] * 6,
        }
    )
    return rfm_table_customer(
        data, "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
    )


def test_first_match_wins(scored):
    result = rfm_segment(
        scored,
        segment_names=["First", "Second"],
        recency_lower=[1, 1],
        recency_upper=[5, 5],
        frequency_lower=[2, 1],
        frequency_upper=[5, 5],
        monetary_lower=[1, 1],
        monetary_upper=[5, 5],
    )
    labels = dict(zip(result["customer_id"], result["segment"]))
    assert labels["a"] == "Second"
    assert labels["e"] == "First"


def test_unmatched_rows_are_others(scored):
    result = rfm_segment(
        scored,
        ["Loyal"],
        [5],
        [5],
        [2],
        [5],
        [1],
        [5],
    )
    labels = dict(zip(result["customer_id"], result["segment"]))
    assert labels["a"] == "Others"
    assert labels["f"] == "Loyal"


def test_bounds_are_inclusive_on_both_ends():
    data = pd.DataFrame(
        {
            "id": list("abcde"),
            "orders": [1, 2, 3, 4, 5],
            "days": [1, 2, 3, 4, 5],
            "revenue": [1, 2, 3, 4, 5],
        }
    )
    table = rfm_table_customer(
        data, "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
    )
    result = rfm_segment(
        table, ["Three"], [3], [3], [3], [3], [3], [3]
    )
    matches = result.loc[result["segment"] == "Three", "customer_id"].tolist()
    assert matches == ["c"]


def test_numeric_names_stay_strings(scored):
    result = rfm_segment(
        scored,
        ["1", "01"],
        [1, 1],
        [5, 5],
        [1, 4],
        [1, 4],
        [1, 1],
        [5, 5],
    )
    assert set(result["segment"]) == {"1", "01"}


def test_duplicate_names_are_allowed(scored):
    result = rfm_segment(
        scored,
        ["Same", "Same"],
        [1, 1],
        [5, 5],
        [4, 1],
        [4, 1],
        [1, 1],
        [5, 5],
    )
    assert set(result["segment"]) == {"Same"}


def test_na_score_becomes_others():
    data = pd.DataFrame(
        {
            "id": ["a", "b", "c"],
            "orders": [1, 2, 3],
            "days": [1, 2, 3],
            "revenue": [10.0, float("nan"), 30.0],
        }
    )
    table = rfm_table_customer(
        data,
        "id",
        "orders",
        "days",
        "revenue",
        dt.date(2026, 1, 10),
        monetary_bins=[5, 20],
    )
    result = rfm_segment(
        table, ["All"], [1], [5], [1], [5], [1], [5]
    )
    labels = dict(zip(result["customer_id"], result["segment"]))
    assert labels == {"a": "All", "b": "Others", "c": "All"}


def test_column_order_matches_r(scored):
    result = rfm_segment(
        scored, ["All"], [1], [5], [1], [5], [1], [5]
    )
    assert result.columns.tolist()[:9] == [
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


def test_accepts_dataframe_and_mapping(scored):
    from_frame = rfm_segment(
        scored.rfm, ["All"], [1], [5], [1], [5], [1], [5]
    )
    from_mapping = rfm_segment(
        {"rfm": scored.rfm}, ["All"], [1], [5], [1], [5], [1], [5]
    )
    assert from_frame["segment"].tolist() == from_mapping["segment"].tolist()


def test_summary_columns_and_aov_rounding(scored):
    result = rfm_segment(
        scored,
        ["All"],
        [1],
        [5],
        [1],
        [5],
        [1],
        [5],
    )
    summary = rfm_segment_summary(result)
    assert summary.columns.tolist() == [
        "segment",
        "customers",
        "orders",
        "revenue",
        "aov",
    ]
    row = summary.iloc[0]
    assert row["customers"] == 6
    assert row["orders"] == 8
    assert row["revenue"] == 6
    assert row["aov"] == round(6 / 8, 2)


def test_summary_propagates_na_like_r():
    data = pd.DataFrame(
        {
            "id": ["a", "b"],
            "orders": [1, 2],
            "days": [1, 2],
            "revenue": [10.0, float("nan")],
        }
    )
    table = rfm_table_customer(
        data,
        "id",
        "orders",
        "days",
        "revenue",
        dt.date(2026, 1, 10),
        monetary_bins=[5, 20],
    )
    result = rfm_segment(table, ["All"], [1], [5], [1], [5], [1], [5])
    summary = rfm_segment_summary(result)
    others = summary.loc[summary["segment"] == "Others"].iloc[0]
    assert pd.isna(others["revenue"])
    assert pd.isna(others["aov"])


def test_summary_sorts_segments_and_includes_others(scored):
    result = rfm_segment(
        scored, ["Zulu"], [5], [5], [2], [5], [1], [5]
    )
    summary = rfm_segment_summary(result)
    assert summary["segment"].tolist() == ["Others", "Zulu"]


def test_summary_empty():
    empty = pd.DataFrame(
        {
            "segment": pd.Series(dtype=object),
            "transaction_count": pd.Series(dtype="int64"),
            "amount": pd.Series(dtype="float64"),
        }
    )
    summary = rfm_segment_summary(empty)
    assert summary.columns.tolist() == [
        "segment",
        "customers",
        "orders",
        "revenue",
        "aov",
    ]
    assert len(summary) == 0
