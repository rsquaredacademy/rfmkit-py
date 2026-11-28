"""Tests for the quirks kept from R and the deliberate rfmkit differences."""

from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
import pytest

from rfmkit import RFMTable, rfm_table_customer, rfm_table_order


def _customers(counts, days=None, revenue=None):
    n = len(counts)
    return pd.DataFrame(
        {
            "id": [f"c{i:02d}" for i in range(1, n + 1)],
            "orders": counts,
            "days": days if days is not None else [1] * n,
            "revenue": revenue if revenue is not None else [1] * n,
        }
    )


def _orders(ids, dates, revenue):
    return pd.DataFrame({"id": ids, "date": dates, "revenue": revenue})


def test_automatic_ties_leave_empty_bins():
    data = _customers([1, 1, 1, 1, 2, 2])
    table = rfm_table_customer(
        data, "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
    )
    assert table.rfm["frequency_score"].tolist() == [1, 1, 1, 1, 4, 4]
    assert set(table.rfm["frequency_score"]) == {1, 4}, "scores 2, 3 and 5 are empty"


def test_all_equal_values_score_511():
    data = _customers([3] * 5, days=[10] * 5, revenue=[7] * 5)
    table = rfm_table_customer(
        data, "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
    )
    assert table.rfm["rfm_score"].tolist() == [511.0] * 5


def test_five_breaks_give_six_frequency_scores():
    data = _customers([1, 2, 3, 4, 5, 6])
    table = rfm_table_customer(
        data,
        "id",
        "orders",
        "days",
        "revenue",
        dt.date(2026, 1, 10),
        frequency_bins=[1, 2, 3, 4, 5],
    )
    assert table.rfm["frequency_score"].tolist() == [2, 3, 4, 5, 6, 6]
    assert table.rfm["rfm_score"].max() > 555


def test_cutpoint_1_31_keeps_26_in_band_five():
    data = _customers([1] * 31, revenue=list(range(1, 32)))
    table = rfm_table_customer(
        data,
        "id",
        "orders",
        "days",
        "revenue",
        dt.date(2026, 1, 10),
        monetary_bins=6,
    )
    assert table.threshold["monetary_lower"].tolist()[1:] == [6, 11, 16, 21, 26]
    score_26 = table.rfm.loc[table.rfm["amount"] == 26, "monetary_score"].item()
    assert score_26 == 5


def test_transaction_row_order_is_id_sorted():
    data = _orders(
        ["b", "A", "a", "B", "10", "2"],
        [dt.date(2025, 1, 1)] * 6,
        [10] * 6,
    )
    table = rfm_table_order(
        data, "id", "date", "revenue", dt.date(2026, 1, 1)
    )
    assert table.rfm["customer_id"].tolist() == ["10", "2", "A", "B", "a", "b"]


def test_customer_row_order_is_input_order():
    data = _customers([1, 2, 3])
    data["id"] = ["z", "a", "m"]
    table = rfm_table_customer(
        data, "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
    )
    assert table.rfm["customer_id"].tolist() == ["z", "a", "m"]


# --- API difference Q5: whole-number bins ----------------------------------


@pytest.mark.parametrize(
    "argument", ["recency_bins", "frequency_bins", "monetary_bins"]
)
def test_q5_fractional_bin_count_is_rejected(argument):
    data = _customers([1, 2, 3])
    kwargs = {argument: 5.5}
    with pytest.raises(ValueError, match=argument):
        rfm_table_customer(
            data, "id", "orders", "days", "revenue", dt.date(2026, 1, 10), **kwargs
        )


def test_q5_zero_and_negative_bins_are_rejected():
    data = _customers([1, 2, 3])
    for value in (0, -2):
        with pytest.raises(ValueError, match="recency_bins"):
            rfm_table_customer(
                data,
                "id",
                "orders",
                "days",
                "revenue",
                dt.date(2026, 1, 10),
                recency_bins=value,
            )


def test_one_item_bin_list_is_rejected():
    data = _customers([1, 2, 3])
    with pytest.raises(ValueError, match="frequency_bins"):
        rfm_table_customer(
            data,
            "id",
            "orders",
            "days",
            "revenue",
            dt.date(2026, 1, 10),
            frequency_bins=[5],
        )


def test_unsorted_custom_breaks_are_rejected():
    data = _customers([1, 2, 3])
    with pytest.raises(ValueError, match="monetary_bins"):
        rfm_table_customer(
            data,
            "id",
            "orders",
            "days",
            "revenue",
            dt.date(2026, 1, 10),
            monetary_bins=[5, 2],
        )


# --- API difference Q6: date-time columns ----------------------------------


def test_q6_order_date_time_column_is_rejected():
    data = pd.DataFrame(
        {
            "id": ["a", "b"],
            "date": pd.to_datetime(["2026-01-01 10:00", "2026-01-02 12:00"]),
            "revenue": [10, 20],
        }
    )
    with pytest.raises(TypeError, match="date"):
        rfm_table_order(
            data, "id", "date", "revenue", dt.date(2026, 1, 10)
        )


def test_q6_customer_timezone_column_is_rejected():
    data = pd.DataFrame(
        {
            "id": ["a", "b"],
            "orders": [1, 2],
            "last_seen": pd.to_datetime(
                ["2026-01-01", "2026-01-02"]
            ).tz_localize("UTC"),
            "revenue": [10, 20],
        }
    )
    with pytest.raises(TypeError, match="last_seen"):
        rfm_table_customer(
            data, "id", "orders", "last_seen", "revenue", dt.date(2026, 1, 10)
        )


def test_date_only_customer_recency_matches_day_counts():
    dates = pd.to_datetime(["2026-01-09", "2026-01-08", "2026-01-07"])
    date_data = pd.DataFrame(
        {
            "id": ["a", "b", "c"],
            "orders": [1, 2, 3],
            "last_seen": dates,
            "revenue": [10.0, 20.0, 30.0],
        }
    )
    day_data = date_data.assign(days=[1, 2, 3]).drop(columns="last_seen")
    by_date = rfm_table_customer(
        date_data, "id", "orders", "last_seen", "revenue", dt.date(2026, 1, 10)
    )
    by_day = rfm_table_customer(
        day_data, "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
    )
    pd.testing.assert_frame_equal(
        by_date.rfm.drop(columns=["last_seen"]), by_day.rfm
    )


def test_customer_date_recency_column_is_kept_last():
    dates = pd.to_datetime(["2026-01-09", "2026-01-08", "2026-01-07"])
    data = pd.DataFrame(
        {
            "id": ["a", "b", "c"],
            "orders": [1, 2, 3],
            "last_seen": dates,
            "revenue": [10.0, 20.0, 30.0],
        }
    )
    table = rfm_table_customer(
        data, "id", "orders", "last_seen", "revenue", dt.date(2026, 1, 10)
    )
    assert "last_seen" in table.rfm.columns
    assert table.rfm.columns[-1] == "last_seen"
    pd.testing.assert_series_equal(
        table.rfm["last_seen"], pd.Series(dates), check_names=False
    )
    day_table = rfm_table_customer(
        data.assign(days=[1, 2, 3]).drop(columns="last_seen"),
        "id",
        "orders",
        "days",
        "revenue",
        dt.date(2026, 1, 10),
    )
    assert "last_seen" not in day_table.rfm.columns


# --- Categorical customer ids: unused categories are dropped (M1) -----------


def test_unused_categorical_customer_ids_are_dropped():
    data = pd.DataFrame(
        {
            "id": pd.Categorical(
                ["a", "b", "c"],
                categories=["a", "b", "c", "d", "zzz"],
            ),
            "date": pd.to_datetime(
                ["2026-01-01", "2026-01-05", "2026-01-10"]
            ),
            "revenue": [10.0, 20.0, 30.0],
            "region": ["north", "north", "south"],
        }
    )
    table = rfm_table_order(
        data,
        "id",
        "date",
        "revenue",
        dt.date(2026, 1, 20),
        recency_bins=2,
        frequency_bins=2,
        monetary_bins=2,
    )
    assert len(table.rfm) == 3
    assert set(table.rfm["customer_id"].astype(str)) == {"a", "b", "c"}
    assert "zzz" not in set(table.rfm["customer_id"].astype(str))
    assert table.rfm["region"].tolist() == ["north", "north", "south"]


# --- API difference Q8: NA in constant metadata ----------------------------


def test_q8_metadata_with_one_na_is_kept():
    data = _orders(
        ["a", "b", "c"],
        [dt.date(2025, 12, 1)] * 3,
        [10, 20, 30],
    )
    data["region"] = ["x", "x", np.nan]
    table = rfm_table_order(
        data, "id", "date", "revenue", dt.date(2026, 1, 1)
    )
    assert "region" in table.rfm.columns
    assert table.rfm.loc[table.rfm["customer_id"] == "a", "region"].item() == "x"
    assert pd.isna(
        table.rfm.loc[table.rfm["customer_id"] == "c", "region"].item()
    )


# --- API difference Q13: empty input ---------------------------------------


def test_q13_empty_order_input_returns_zero_rows():
    data = pd.DataFrame(
        {
            "id": pd.Series(dtype=object),
            "date": pd.Series(dtype="datetime64[ns]"),
            "revenue": pd.Series(dtype="float64"),
        }
    )
    table = rfm_table_order(
        data, "id", "date", "revenue", dt.date(2026, 1, 10)
    )
    assert isinstance(table, RFMTable)
    assert len(table.rfm) == 0
    assert list(table.rfm.columns) == [
        "customer_id",
        "recency_days",
        "transaction_count",
        "amount",
        "recency_score",
        "frequency_score",
        "monetary_score",
        "rfm_score",
    ]
    assert len(table.threshold) == 0


def test_q13_empty_customer_input_returns_zero_rows():
    data = pd.DataFrame(
        {
            "id": pd.Series(dtype=object),
            "orders": pd.Series(dtype="int64"),
            "days": pd.Series(dtype="float64"),
            "revenue": pd.Series(dtype="float64"),
        }
    )
    table = rfm_table_customer(
        data, "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
    )
    assert len(table.rfm) == 0
    assert len(table.threshold) == 0


# --- API difference Q15/Q16: counts ---------------------------------------


def test_q15_fractional_counts_are_rejected_up_front():
    data = _customers([2.5, 2.9, 3])
    with pytest.raises(ValueError, match="orders"):
        rfm_table_customer(
            data, "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
        )


def test_q16_counts_above_int32_are_kept():
    big = 2**31
    data = _customers([big], days=[1], revenue=[10])
    table = rfm_table_customer(
        data, "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
    )
    assert int(table.rfm["transaction_count"].iloc[0]) == big
    assert table.rfm["transaction_count"].dtype == np.dtype("int64")


def test_q16_counts_beyond_int64_are_rejected():
    data = _customers([2**63], days=[1], revenue=[10])
    with pytest.raises(ValueError, match="orders"):
        rfm_table_customer(
            data, "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
        )


# --- Text analysis date -----------------------------------------------------


def test_text_analysis_date_is_an_error():
    data = _customers([1, 2, 3])
    with pytest.raises(TypeError, match="analysis_date"):
        rfm_table_customer(
            data, "id", "orders", "days", "revenue", "2026-01-10"
        )


# --- Misc surface -----------------------------------------------------------


def test_result_object_is_frozen():
    data = _customers([1, 2, 3])
    table = rfm_table_customer(
        data, "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
    )
    with pytest.raises(Exception):
        table.analysis_date = dt.date(2026, 1, 1)


def test_duplicate_customer_ids_are_rejected():
    data = _customers([1, 2])
    data["id"] = ["a", "a"]
    with pytest.raises(ValueError, match="Duplicated customer IDs"):
        rfm_table_customer(
            data, "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
        )


def test_varying_metadata_is_dropped_with_message():
    data = _orders(["a", "a", "b"], [dt.date(2025, 12, 1)] * 3, [10, 20, 30])
    data["city"] = ["x", "y", "z"]
    with pytest.warns(UserWarning, match="city"):
        table = rfm_table_order(
            data, "id", "date", "revenue", dt.date(2026, 1, 1)
        )
    assert "city" not in table.rfm.columns


def test_missing_revenue_automatic_bins_error():
    data = _customers([1, 2, 3], revenue=[10, np.nan, 30])
    with pytest.raises(ValueError, match="missing values|NaN"):
        rfm_table_customer(
            data, "id", "orders", "days", "revenue", dt.date(2026, 1, 10)
        )
