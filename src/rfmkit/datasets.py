"""Bundled example data."""

from __future__ import annotations

from importlib import resources

import pandas as pd


def load_orders() -> pd.DataFrame:
    """Load the bundled synthetic business order table.

    The data is a two-year order history for 1,000 customers of an online
    store, generated with a fixed seed by ``tools/generate_orders.py``.

    Returns
    -------
    pandas.DataFrame
        Columns ``customer_id`` (str), ``order_date`` (datetime64[ns]) and
        ``revenue`` (float64), one row per order.

    Examples
    --------
    >>> from rfmkit import load_orders
    >>> orders = load_orders()
    >>> list(orders.columns)
    ['customer_id', 'order_date', 'revenue']
    >>> len(orders)
    5000
    """
    path = resources.files("rfmkit").joinpath("data/orders.csv")
    with resources.as_file(path) as csv_path:
        orders = pd.read_csv(csv_path, parse_dates=["order_date"])
    orders["customer_id"] = orders["customer_id"].astype(str)
    orders["revenue"] = orders["revenue"].astype(float)
    return orders
