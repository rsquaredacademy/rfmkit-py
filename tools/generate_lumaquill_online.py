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
The model describes buying behaviour only.  No rule looks at recency, a last
order date or a revenue cap: RFM segments are not inputs and are never steered.

* About 1,000 customers sign up between June 2023 and December 2025.  Signup
  is slightly more likely later in the window (a gently growing store), so
  recent first-time buyers exist naturally.
* Each customer has a latent tier (light 60%, regular 30%, heavy 10%).  The
  tier sets an annual order rate (about 4.7, 8 and 9 orders a year), a
  typical order value (about 35, 58 and 70 currency units), and a median
  active lifetime (about 6, 14 and 30 months).  Every one of those is noisy at
  the customer level; the tier only moves the centre.  The rate uses a gamma
  multiplier (shape 2.5) and the order value a lognormal one, so some light
  buyers are frequent and some heavy buyers are quiet, but nobody is an
  extreme outlier: the busiest customer has about 42 orders in the two years.
* Orders follow a Poisson process over the customer's active life, starting
  at signup.  The rate is multiplied by a monthly seasonal index (November and
  December are the peak, summer is mildly quiet).  Customers stop buying when
  their active lifetime ends; the lifetime is Weibull with shape 1 (that is,
  exponential), so short and long lives both occur.
* Order values are lognormal around the customer's typical value, with a mild
  price trend over the period and a 5.00 minimum.
* The order file is a two-year export (2024-01-01 to 2025-12-31).  Customers
  who signed up before the export and stopped buying before it are not in the
  customer file, so every listed customer has at least one order in the
  export.  That is a property of the export, not a segment rule.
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
ANALYSIS_DATE = dt.date(2026, 1, 1)

TIERS = ("light", "regular", "heavy")
TIER_PROBABILITIES = (0.60, 0.30, 0.10)

# Plain behavioural parameters.  The tier moves the centre; customer-level
# noise decides where each person actually lands.
ANNUAL_ORDER_RATE = {"light": 4.7, "regular": 8.0, "heavy": 9.0}
TYPICAL_ORDER_VALUE = {"light": 35.0, "regular": 58.0, "heavy": 70.0}
MEDIAN_ACTIVE_DAYS = {"light": 183.0, "regular": 426.0, "heavy": 913.0}

# Customer-level gamma noise on the order rate (mean 1) and lognormal noise on
# the customer's typical order value.  Shape 2.5 keeps a right tail without the
# exponential tail of shape 1, so no customer becomes a 100-order outlier.
RATE_GAMMA_SHAPE = 2.5
CUSTOMER_VALUE_SIGMA = 0.30
ORDER_VALUE_SIGMA = 0.35
LIFE_WEIBULL_SHAPE = 1.0

MIN_ORDER_VALUE = 5.0
PRICE_TREND = 0.07  # +7% over the two-year export window

# Monthly seasonal index, January to December, normalised to mean 1.
_MONTH_SEASON = np.array(
    [0.95, 0.90, 0.98, 1.00, 0.98, 0.88, 0.82, 0.84, 0.95, 1.05, 1.65, 1.60]
)
MONTH_FACTOR = _MONTH_SEASON / _MONTH_SEASON.mean()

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
    chosen = rng.permutation(len(combinations))
    return [f"{combinations[i][0]} {combinations[i][1]}" for i in chosen]


def _pick_signup(rng: np.random.Generator) -> dt.date:
    """One signup date, a little more likely towards the end of the window."""
    span = (END - SIGNUP_START).days
    u = float(rng.random())
    # Invert the linear density w(t) = a + b*t by rejection-free solve.
    a, b = 0.75, 0.50
    frac = (-a + np.sqrt(a * a + 2.0 * b * u)) / b
    return SIGNUP_START + dt.timedelta(days=int(round(frac * span)))


def _active_days(rng: np.random.Generator, tier: str) -> float:
    """Sample a Weibull active lifetime with the tier's median."""
    shape = LIFE_WEIBULL_SHAPE
    scale = MEDIAN_ACTIVE_DAYS[tier] / (np.log(2.0) ** (1.0 / shape))
    return float(scale * (-np.log(1.0 - rng.random())) ** (1.0 / shape))


def _customer_orders(
    rng: np.random.Generator, tier: str, signup: dt.date
) -> list[tuple[dt.date, float]]:
    """Simulate one customer's orders from signup until churn."""
    rate = (
        ANNUAL_ORDER_RATE[tier]
        * float(rng.gamma(RATE_GAMMA_SHAPE, 1.0 / RATE_GAMMA_SHAPE))
    )
    customer_value = TYPICAL_ORDER_VALUE[tier] * float(
        np.exp(rng.normal(0.0, CUSTOMER_VALUE_SIGMA))
    )
    churn = signup + dt.timedelta(days=_active_days(rng, tier))
    last = min(churn, END)

    if signup > END or last < signup:
        return []

    # The signup purchase is the first order; later orders are a Poisson
    # process over the remaining active life, shaped by the monthly index.
    days = [signup + dt.timedelta(days=i) for i in range((last - signup).days + 1)]
    later_days = days[1:]
    dates = [signup]
    if later_days:
        weights = np.array([_month_factor(day) for day in later_days], dtype=float)
        expected = rate * float(weights.sum()) / 365.0
        later = min(int(rng.poisson(max(expected, 0.0))), len(later_days))
        if later:
            picks = rng.choice(
                len(later_days), size=later, replace=False, p=weights / weights.sum()
            )
            dates.extend(later_days[i] for i in picks)
    dates.sort()

    # A mild price trend over the period; order values are lognormal around
    # the customer's typical value.
    mu = np.log(customer_value) - ORDER_VALUE_SIGMA**2 / 2.0
    trend = 1.0 + PRICE_TREND * (
        np.array([(day - START).days for day in dates], dtype=float) / 730.0
    )
    revenues = np.maximum(
        MIN_ORDER_VALUE,
        np.round(
            rng.lognormal(mu, ORDER_VALUE_SIGMA, size=len(dates)) * trend,
            2,
        ),
    )
    return list(zip(dates, revenues))


def build() -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(SEED)
    names = _invented_names(rng)

    customer_rows: list[tuple[str, str, dt.date, str]] = []
    order_rows: list[tuple[str, dt.date, float]] = []

    while len(customer_rows) < N_CUSTOMERS:
        candidate = len(customer_rows) + 1
        customer_id = f"LQ-C-{candidate:05d}"
        tier = str(rng.choice(TIERS, p=TIER_PROBABILITIES))
        signup = _pick_signup(rng)
        channel = str(rng.choice(CHANNELS, p=CHANNEL_PROBABILITIES))
        orders = [
            (day, revenue)
            for day, revenue in _customer_orders(rng, tier, signup)
            if START <= day <= END
        ]
        if not orders:
            # The customer file is the set of customers who bought during the
            # two-year export.  A pre-export customer who churned before it
            # has no orders and is simply not part of this export.
            continue
        customer_rows.append(
            (customer_id, names[len(customer_rows)], signup, channel)
        )
        order_rows.extend(
            (customer_id, day, revenue) for day, revenue in orders
        )

    customers = pd.DataFrame(
        customer_rows,
        columns=["customer_id", "customer_name", "signup_date", "acquisition_channel"],
    )
    orders = pd.DataFrame(order_rows, columns=["customer_id", "order_date", "revenue"])
    orders = orders.sort_values(
        ["order_date", "customer_id"], kind="mergesort"
    ).reset_index(drop=True)
    orders.insert(0, "order_id", [f"LQ-O-{i + 1:06d}" for i in range(len(orders))])

    assert len(orders) == orders["order_id"].nunique()
    assert orders["customer_id"].nunique() == N_CUSTOMERS
    assert len(customers) == N_CUSTOMERS
    assert customers["customer_name"].is_unique
    assert orders["revenue"].min() >= MIN_ORDER_VALUE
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
