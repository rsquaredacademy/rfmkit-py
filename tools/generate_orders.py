#!/usr/bin/env python3
"""Generate the bundled synthetic order table.

Deterministic: the same Python/NumPy versions produce the same CSV.  Run from
the repository root:

    python tools/generate_orders.py

The output is ``src/rfmkit/data/orders.csv``: 1,000 customers and 5,000 orders
over two calendar years.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd

N_CUSTOMERS = 1000
N_ORDERS = 5000
START = dt.date(2024, 1, 1)
END = dt.date(2025, 12, 31)
SEED = 20261128


def main() -> None:
    rng = np.random.default_rng(SEED)

    customer_ids = np.array([f"C{i:04d}" for i in range(1, N_CUSTOMERS + 1)])
    total_days = (END - START).days + 1

    # Customer propensity -> order counts.  Every customer gets at least one
    # order; the rest are allocated by a lognormal propensity, exactly 4,000.
    propensity = rng.lognormal(mean=0.0, sigma=0.65, size=N_CUSTOMERS)
    propensity = propensity / propensity.sum()
    extra = rng.multinomial(N_ORDERS - N_CUSTOMERS, propensity)
    counts = extra + 1

    # Each customer is active in a window that starts somewhere in the first
    # 70% of the period; the window is widest for high-propensity customers.
    start_day = rng.integers(0, int(total_days * 0.7), size=N_CUSTOMERS)
    span = np.clip(
        (total_days - start_day) * rng.uniform(0.25, 1.0, size=N_CUSTOMERS),
        1,
        total_days,
    ).astype(int)

    rows: list[tuple[str, dt.date, float]] = []
    for cid, n, s, width in zip(customer_ids, counts, start_day, span):
        offsets = np.sort(rng.integers(0, width, size=int(n)))
        # A little recency skew: high-propensity customers buy later.
        if n > 3 and rng.random() < 0.5:
            offsets[-1] = min(width - 1, int(offsets[-1] * 1.1) + 1)
        dates = [START + dt.timedelta(days=int(s + off)) for off in offsets]
        revenue = np.round(rng.lognormal(mean=3.6, sigma=0.55, size=int(n)), 2)
        rows.extend((cid, date, float(amount)) for date, amount in zip(dates, revenue))

    orders = pd.DataFrame(rows, columns=["customer_id", "order_date", "revenue"])
    orders = orders.sort_values(["order_date", "customer_id"], kind="mergesort")
    orders = orders.reset_index(drop=True)
    assert len(orders) == N_ORDERS
    assert orders["customer_id"].nunique() == N_CUSTOMERS
    assert orders["revenue"].min() > 0

    out = Path(__file__).resolve().parents[1] / "src" / "rfmkit" / "data" / "orders.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    orders.to_csv(out, index=False, date_format="%Y-%m-%d", lineterminator="\n")
    print(f"wrote {out} ({len(orders)} orders, {orders['customer_id'].nunique()} customers)")


if __name__ == "__main__":
    main()
