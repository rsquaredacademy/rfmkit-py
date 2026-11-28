"""Tests for the bundled example data."""

from __future__ import annotations

import datetime as dt

import pandas as pd

from rfmkit import load_orders, rfm_table_order


def test_load_orders_shape_and_columns():
    orders = load_orders()
    assert len(orders) == 5000
    assert orders["customer_id"].nunique() == 1000
    assert orders.columns.tolist() == ["customer_id", "order_date", "revenue"]
    assert str(orders["order_date"].dtype).startswith("datetime64")
    assert str(orders["revenue"].dtype) == "float64"
    assert orders["revenue"].min() > 0


def test_load_orders_spans_two_years():
    orders = load_orders()
    assert orders["order_date"].min() >= pd.Timestamp("2024-01-01")
    assert orders["order_date"].max() <= pd.Timestamp("2025-12-31")


def test_readme_example_runs():
    orders = load_orders()
    table = rfm_table_order(
        orders,
        "customer_id",
        "order_date",
        "revenue",
        pd.Timestamp("2026-01-01"),
    )
    assert len(table.rfm) == 1000
    assert len(table.threshold) == 5
    assert table.rfm["rfm_score"].between(111, 555).all()
    assert str(table.rfm["rfm_score"].dtype) == "int64"
    assert table.rfm["customer_id"].is_monotonic_increasing
