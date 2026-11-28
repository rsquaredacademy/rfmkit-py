#!/usr/bin/env python3
"""Generate the bundled Lumaquill Online example data.

Lumaquill Online is the fictional online store of the Lumaquill retail chain
used by the rfmkit videos.  Everything here is simulated: the company, the
people and the orders are invented.  The data is released under rfmkit's MIT
licence.

The generator is seeded and deterministic.  Two runs on the same Python and
NumPy versions produce byte-identical CSV files.  Run from the repository root:

    python tools/generate_lumaquill_online.py

Outputs (both committed):

* ``src/rfmkit/data/customers.csv``
* ``src/rfmkit/data/orders.csv``

Design
------
* 1,000 customers, each with a latent spend tier: light (60%), regular (30%)
  and heavy (10%).  Heavy buyers place more orders and have a larger order
  value, so frequency and monetary value are positively correlated.
* Heavy buyers are established customers: they are acquired by September 2024
  and stay active, so they are recent, frequent and high-spending.
* Regular buyers have a shorter active life.  Their window ends at least 100
  days before the analysis date, so they populate the mid-recency segments.
* Light buyers are either one-time buyers (80%) or frequent small-basket
  buyers (20%).  Both spend little, which keeps "Others" low on average order
  value.
* Acquisition runs across the whole window, including customers who first buy
  in the last 60 days, so "New Customers" exists.
* Customers churn after a random active lifetime, so Lost, At Risk and
  Can't Lose Them all exist.
* Order volume peaks in November-December (about 1.7x an average month) and
  dips in summer.  Revenue is positive, in currency units, rounded to 2 dp.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 20261128
N_CUSTOMERS = 1000
START = dt.date(2024, 1, 1)
END = dt.date(2025, 12, 31)
SIGNUP_START = dt.date(2023, 6, 1)
HEAVY_SIGNUP_CUTOFF = dt.date(2024, 9, 30)
REGULAR_SIGNUP_CUTOFF = dt.date(2025, 6, 30)
REGULAR_LAST_ORDER_CAP = dt.date(2025, 9, 22)  # 100 days before END
ANALYSIS_DATE = dt.date(2026, 1, 1)

TIERS = ("light", "regular", "heavy")
TIER_PROBABILITIES = (0.60, 0.30, 0.10)

# Orders per year and average order value by latent tier.
ANNUAL_ORDER_RATE = {"light": 15.0, "regular": 5.0, "heavy": 30.0}
AVERAGE_ORDER_VALUE = {"light": 4.0, "regular": 100.0, "heavy": 200.0}
ACTIVE_LIFE_DAYS = {"light": 300.0, "regular": 300.0, "heavy": 3000.0}

# Variation in the annual rate and in the customer's average order value.
RATE_SIGMA = {"light": 0.10, "regular": 0.30, "heavy": 0.10}
AOV_SIGMA = {"light": 0.07, "regular": 0.07, "heavy": 0.07}
AOV_LIFE_SLOPE = {"light": 0.0, "regular": 0.5, "heavy": 0.0}
ORDER_VALUE_SIGMA = 0.18

# Seasonal index, January to December.  Nov-Dec average about 1.7x.
MONTH_FACTOR = np.array(
    [0.95, 0.88, 0.98, 0.97, 0.92, 0.82, 0.76, 0.78, 0.92, 1.02, 1.60, 1.55]
)

# Invented names; no real people are represented.
FIRST_NAMES = [
    "Alder", "Briony", "Calder", "Dara", "Elowen", "Fenn", "Galen", "Hollis",
    "Isolde", "Jory", "Kestrel", "Liora", "Marlowe", "Nerys", "Orin", "Perrin",
    "Quenna", "Riven", "Sable", "Tamsin", "Ulric", "Vesper", "Wren", "Xanthe",
    "Yarrow", "Zephyr", "Anwen", "Bram", "Coralie", "Dorian", "Eira", "Fable",
    "Gideon", "Haven", "Indra", "Juniper", "Koa", "Lark", "Mira", "Nolan",
    "Opal", "Peregrine", "Rhea", "Silas", "Thalia", "Ulla", "Vale", "Willow",
    "Yara", "Zora",
]
LAST_NAMES = [
    "Ashdown", "Bellweather", "Cinder", "Dunmore", "Emberly", "Fairwind",
    "Glimmer", "Holloway", "Inkwood", "Jasper", "Kindle", "Larkspur", "Moss",
    "Nightbloom", "Orchard", "Pine", "Quarry", "Ravenscroft", "Silver", "Thorn",
    "Umber", "Vale", "Whitlow", "Yarrow", "Zephyrine", "Briar", "Cresswell",
    "Drift", "Ellery", "Frost", "Greystone", "Hazel", "Ivywood", "Juniper",
    "Kestrel", "Lumen", "Marlow", "Nettle", "Oakes", "Petal",
]
CHANNELS = ["Organic Search", "Paid Social", "Email", "Referral", "Marketplace"]
CHANNEL_PROBABILITIES = (0.34, 0.26, 0.12, 0.16, 0.12)


def _month_factor(day: dt.date) -> float:
    return float(MONTH_FACTOR[day.month - 1])


def _invented_names(rng: np.random.Generator) -> list[str]:
    combinations = [(first, last) for first in FIRST_NAMES for last in LAST_NAMES]
    chosen = rng.permutation(len(combinations))[:N_CUSTOMERS]
    return [f"{combinations[i][0]} {combinations[i][1]}" for i in chosen]


def _pick_signup_days(rng: np.random.Generator) -> list[dt.date]:
    days = [
        SIGNUP_START + dt.timedelta(days=i)
        for i in range((END - SIGNUP_START).days + 1)
    ]
    span = (END - SIGNUP_START).days
    weights = np.array(
        [1.15 - 0.3 * ((day - SIGNUP_START).days / span) for day in days]
    )
    weights = weights / weights.sum()
    picked = rng.choice(len(days), size=N_CUSTOMERS, p=weights, replace=True)
    return [days[i] for i in picked]


def _move_early(
    rng: np.random.Generator,
    signup: list[dt.date],
    tier: np.ndarray,
    which: str,
    cutoff: dt.date,
) -> None:
    """Move a tier's late signups before ``cutoff`` (in place)."""
    span = (cutoff - SIGNUP_START).days + 1
    for cid in range(N_CUSTOMERS):
        if tier[cid] == which and signup[cid] > cutoff:
            signup[cid] = SIGNUP_START + dt.timedelta(days=int(rng.integers(0, span)))


def _customer_orders(
    rng: np.random.Generator,
    tier: str,
    signup: dt.date,
    light_habit: bool,
) -> list[tuple[dt.date, float]]:
    """Generate one customer's order dates and revenues."""
    if signup >= START:
        first = signup + dt.timedelta(days=int(rng.integers(0, 30)))
    else:
        first = START + dt.timedelta(days=int(rng.integers(0, 120)))
    first = min(first, END)

    rate_z = float(rng.normal(0.0, RATE_SIGMA[tier]))
    rate = ANNUAL_ORDER_RATE[tier] * float(np.exp(rate_z))

    life_z = float(rng.normal(0.0, 0.6))
    life = ACTIVE_LIFE_DAYS[tier] * float(np.exp(life_z))
    minimum_life = 1200.0 if tier == "heavy" else 120.0
    life = float(np.clip(life, minimum_life, 1500.0))
    last = min(END, first + dt.timedelta(days=int(life)))
    if tier == "regular":
        # Regular customers are not the most recent buyers: their window ends
        # before the last quarter, which gives the mid-recency segments room.
        last = min(last, REGULAR_LAST_ORDER_CAP)
        if last < first:
            last = first
    exposure = max(1, (last - first).days + 1)

    expected = rate * exposure / 365.0
    if tier == "light" and not light_habit:
        count = 1
    else:
        count = max(1, int(rng.poisson(max(expected, 0.05))))
    count = min(count, exposure)

    days = [first + dt.timedelta(days=i) for i in range(exposure)]
    weights = np.array([_month_factor(day) for day in days], dtype=float)
    weights = weights / weights.sum()
    picks = rng.choice(len(days), size=count, replace=False, p=weights)
    dates = sorted(days[i] for i in picks)

    # Heavy buyers shop right up to the end of the window.
    if tier == "heavy" and last == END:
        dates[-1] = END - dt.timedelta(days=int(rng.integers(0, 8)))
        dates = sorted(set(dates))

    base_aov = 20.0 if (tier == "light" and not light_habit) else AVERAGE_ORDER_VALUE[tier]
    aov_z = AOV_LIFE_SLOPE[tier] * life_z
    customer_aov = base_aov * float(
        np.exp(aov_z + rng.normal(0.0, AOV_SIGMA[tier]))
    )
    mu = np.log(customer_aov) - ORDER_VALUE_SIGMA**2 / 2.0

    # Prices rise gently over the period, and customers buy slightly larger
    # baskets as their tenure grows.
    calendar_uplift = 1.0 + 0.12 * (
        np.array([(day - START).days for day in dates]) / 730.0
    )
    tenure_uplift = 1.0 + 0.4 * (
        np.array([(day - first).days for day in dates]) / 730.0
    )
    revenues = np.maximum(
        1.0,
        np.round(
            rng.lognormal(mu, ORDER_VALUE_SIGMA, size=len(dates))
            * calendar_uplift
            * tenure_uplift,
            2,
        ),
    )
    if tier == "regular":
        revenues = np.minimum(revenues, 120.0)
    return list(zip(dates, revenues))


def build() -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(SEED)

    tier = rng.choice(TIERS, size=N_CUSTOMERS, p=TIER_PROBABILITIES)
    light_habit = rng.random(N_CUSTOMERS) < 0.20
    signup = _pick_signup_days(rng)
    _move_early(rng, signup, tier, "heavy", HEAVY_SIGNUP_CUTOFF)
    _move_early(rng, signup, tier, "regular", REGULAR_SIGNUP_CUTOFF)
    channel = rng.choice(
        CHANNELS, size=N_CUSTOMERS, p=CHANNEL_PROBABILITIES
    )

    customers = pd.DataFrame(
        {
            "customer_id": [f"LQ-C-{i + 1:05d}" for i in range(N_CUSTOMERS)],
            "customer_name": _invented_names(rng),
            "signup_date": signup,
            "acquisition_channel": channel,
        }
    )

    rows: list[tuple[str, dt.date, float]] = []
    for cid in range(N_CUSTOMERS):
        customer_id = f"LQ-C-{cid + 1:05d}"
        for order_date, revenue in _customer_orders(
            rng, str(tier[cid]), signup[cid], bool(light_habit[cid])
        ):
            rows.append((customer_id, order_date, revenue))

    orders = pd.DataFrame(rows, columns=["customer_id", "order_date", "revenue"])
    orders = orders.sort_values(
        ["order_date", "customer_id"], kind="mergesort"
    ).reset_index(drop=True)
    orders.insert(0, "order_id", [f"LQ-O-{i + 1:06d}" for i in range(len(orders))])

    assert len(orders) == orders["order_id"].nunique()
    assert orders["customer_id"].nunique() == N_CUSTOMERS
    assert orders["revenue"].min() > 0
    assert orders["order_date"].min() >= START
    assert orders["order_date"].max() <= END
    return customers, orders


def main() -> None:
    customers, orders = build()
    out = Path(__file__).resolve().parents[1] / "src" / "rfmkit" / "data"
    out.mkdir(parents=True, exist_ok=True)
    customers.to_csv(
        out / "customers.csv", index=False, date_format="%Y-%m-%d", lineterminator="\n"
    )
    orders.to_csv(
        out / "orders.csv", index=False, date_format="%Y-%m-%d", lineterminator="\n"
    )
    print(
        f"wrote {out / 'customers.csv'} ({len(customers)} customers) and "
        f"{out / 'orders.csv'} ({len(orders)} orders)"
    )


if __name__ == "__main__":
    main()
