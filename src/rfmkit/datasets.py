"""Bundled example data."""

from __future__ import annotations

from importlib import resources

import pandas as pd


def load_orders() -> pd.DataFrame:
    """Load the bundled Lumaquill Online order table.

    Lumaquill Online is the fictional online store of the Lumaquill retail
    chain.  The data is simulated with a fixed seed by
    ``tools/generate_lumaquill_online.py``: 1,000 invented customers and 5,118
    orders between 1 January 2024 and 31 December 2025.  It is released under
    rfmkit's MIT licence.

    Returns
    -------
    pandas.DataFrame
        Columns ``order_id`` (str), ``customer_id`` (str), ``order_date``
        (datetime64[ns]) and ``revenue`` (float64), one row per order.

    Examples
    --------
    >>> from rfmkit import load_orders
    >>> orders = load_orders()
    >>> list(orders.columns)
    ['order_id', 'customer_id', 'order_date', 'revenue']
    >>> len(orders)
    5118
    """
    path = resources.files("rfmkit").joinpath("data/orders.csv")
    with resources.as_file(path) as csv_path:
        orders = pd.read_csv(csv_path, parse_dates=["order_date"])
    orders["order_id"] = orders["order_id"].astype(str)
    orders["customer_id"] = orders["customer_id"].astype(str)
    orders["revenue"] = orders["revenue"].astype(float)
    return orders


def load_customers() -> pd.DataFrame:
    """Load the bundled Lumaquill Online customer table.

    One row per customer: the Lumaquill-style customer id, an invented name,
    the signup date and the acquisition channel.  The same simulated data note
    as :func:`load_orders` applies.

    Returns
    -------
    pandas.DataFrame
        Columns ``customer_id`` (str), ``customer_name`` (str),
        ``signup_date`` (datetime64[ns]) and ``acquisition_channel`` (str).

    Examples
    --------
    >>> from rfmkit import load_customers
    >>> customers = load_customers()
    >>> list(customers.columns)
    ['customer_id', 'customer_name', 'signup_date', 'acquisition_channel']
    >>> len(customers)
    1000
    """
    path = resources.files("rfmkit").joinpath("data/customers.csv")
    with resources.as_file(path) as csv_path:
        customers = pd.read_csv(csv_path, parse_dates=["signup_date"])
    customers["customer_id"] = customers["customer_id"].astype(str)
    customers["customer_name"] = customers["customer_name"].astype(str)
    customers["acquisition_channel"] = customers["acquisition_channel"].astype(str)
    return customers
