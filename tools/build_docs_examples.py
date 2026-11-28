#!/usr/bin/env python3
"""Generate the executed examples and chart used by the documentation.

Every printed block in ``docs/_snippets`` is produced by running the code in
this script, so the site never shows invented numbers.  The script also writes
the segment-summary chart to ``docs/assets/images/segment-summary.png``.

Run from anywhere; the script changes to the repository root first:

    python tools/build_docs_examples.py

The generated snippets are committed.  To prove that they match a fresh run,
run the script again and check that git reports no changes.
"""

from __future__ import annotations

import contextlib
import io
import os
import sys
from pathlib import Path
from typing import Any

os.environ.setdefault("MPLBACKEND", "Agg")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib

matplotlib.use("Agg")

import pandas as pd

from rfmkit import (
    load_customers,
    load_orders,
    rfm_plot_segment_summary,
    rfm_segment,
    rfm_segment_summary,
    rfm_table_customer,
    rfm_table_order,
)

SNIPPETS = ROOT / "docs" / "_snippets"
IMAGES = ROOT / "docs" / "assets" / "images"
IMAGE_NAME = "segment-summary.png"

# The recommended six segments: recency score x combined FM score.
SIX_NAMES = [
    "Champions",
    "Loyal",
    "New / promising",
    "Needs attention",
    "At risk (high value)",
    "Lost / hibernating",
]

# R rfm's ten standard segments, with the vignette thresholds.
SEGMENT_NAMES = [
    "Champions",
    "Potential Loyalist",
    "Loyal Customers",
    "Promising",
    "New Customers",
    "Can't Lose Them",
    "At Risk",
    "Need Attention",
    "About To Sleep",
    "Lost",
]
RECENCY_LOWER = [5, 3, 2, 3, 4, 1, 1, 1, 2, 1]
RECENCY_UPPER = [5, 5, 4, 4, 5, 2, 2, 3, 3, 1]
FREQUENCY_LOWER = [5, 3, 2, 1, 1, 3, 2, 3, 1, 1]
FREQUENCY_UPPER = [5, 5, 4, 3, 3, 4, 5, 5, 3, 5]
MONETARY_LOWER = [5, 2, 2, 3, 1, 4, 4, 3, 1, 1]
MONETARY_UPPER = [5, 5, 4, 5, 5, 5, 5, 5, 4, 5]


def _segments_code() -> str:
    """Return the ten-segment call used by the classic example."""
    names = ",\n        ".join(f'"{name}"' for name in SEGMENT_NAMES)
    return (
        "segments = rfm_segment(\n"
        "    table,\n"
        "    segment_names=[\n"
        f"        {names},\n"
        "    ],\n"
        f"    recency_lower={RECENCY_LOWER!r},\n"
        f"    recency_upper={RECENCY_UPPER!r},\n"
        f"    frequency_lower={FREQUENCY_LOWER!r},\n"
        f"    frequency_upper={FREQUENCY_UPPER!r},\n"
        f"    monetary_lower={MONETARY_LOWER!r},\n"
        f"    monetary_upper={MONETARY_UPPER!r},\n"
        ")"
    )


def _six_segment_code() -> str:
    """Return the six-segment step that runs on the scored table."""
    names = ",\n        ".join(f'"{name}"' for name in SIX_NAMES)
    return (
        "import numpy as np\n"
        "\n"
        "segments = table.rfm.copy()\n"
        "segments[\"fm\"] = np.round(\n"
        "    (segments[\"frequency_score\"] + segments[\"monetary_score\"]) / 2\n"
        ").astype(int)\n"
        "\n"
        "r, fm = segments[\"recency_score\"], segments[\"fm\"]\n"
        "segments[\"segment\"] = np.select(\n"
        "    [\n"
        "        (r >= 4) & (fm >= 4),  # Champions\n"
        "        ((r == 3) & (fm >= 4)) | ((r >= 4) & (fm == 3)),  # Loyal\n"
        "        (r >= 4) & (fm <= 2),  # New / promising\n"
        "        (r == 3) & (fm <= 3),  # Needs attention\n"
        "        (r <= 2) & (fm >= 3),  # At risk (high value)\n"
        "        (r <= 2) & (fm <= 2),  # Lost / hibernating\n"
        "    ],\n"
        "    [\n"
        f"        {names},\n"
        "    ],\n"
        "    default=\"\",\n"
        ")\n"
        "assert (segments[\"segment\"] != \"\").all()"
    )


SIX_ORDER_PRINT = """\
print(
    summary.set_index("segment")
    .loc[
        [
            "Champions",
            "Loyal",
            "New / promising",
            "Needs attention",
            "At risk (high value)",
            "Lost / hibernating",
        ]
    ]
    .reset_index()
    .to_string(index=False)
)
"""


def render(name: str, code: str, namespace: dict[str, Any]) -> None:
    """Run ``code``, capture stdout, and write the code/output snippet."""
    code = code.replace("SIX = _six_segment_code()", _six_segment_code())
    code = code.replace("SEGMENTS = _segments_code()", _segments_code())
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        exec(compile(code, name, "exec"), namespace)
    output = buffer.getvalue().rstrip("\n")
    if not output:
        raise RuntimeError(f"{name} produced no output")
    snippet = (
        "```python\n"
        f"{code.strip()}\n"
        "```\n\n"
        "```text { .output }\n"
        f"{output}\n"
        "```\n"
    )
    (SNIPPETS / f"{name}.md").write_text(snippet, encoding="utf-8", newline="\n")


def write_changelog() -> None:
    """Copy ``CHANGELOG.md`` into the docs snippets, minus its top heading."""
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    lines = text.splitlines()
    if lines and lines[0].strip() == "# Changelog":
        lines = lines[1:]
    body = "\n".join(lines).strip() + "\n"
    (SNIPPETS / "changelog.md").write_text(body, encoding="utf-8", newline="\n")


def render_figure(name: str, code: str, namespace: dict[str, Any]) -> None:
    """Run a chart snippet and append the saved figure to its snippet."""
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        exec(compile(code, name, "exec"), namespace)
    output = buffer.getvalue().rstrip("\n")
    figure = IMAGES / IMAGE_NAME
    if not figure.is_file():
        raise RuntimeError(f"{name} did not write {figure}")
    snippet = (
        "```python\n"
        f"{code.strip()}\n"
        "```\n\n"
        "```text { .output }\n"
        f"{output}\n"
        "```\n\n"
        f"![Customers by segment](assets/images/{IMAGE_NAME})\n"
    )
    (SNIPPETS / f"{name}.md").write_text(snippet, encoding="utf-8", newline="\n")


HOME_TABLE = """\
import pandas as pd
from rfmkit import load_orders, rfm_table_order

orders = load_orders()
table = rfm_table_order(
    orders[["customer_id", "order_date", "revenue"]],
    customer_id="customer_id",
    order_date="order_date",
    revenue="revenue",
    analysis_date=pd.Timestamp("2026-01-01"),
)

print(
    table.rfm[
        [
            "customer_id",
            "recency_days",
            "transaction_count",
            "amount",
            "rfm_score",
        ]
    ]
    .head(3)
    .to_string(index=False)
)
"""

HOME_SEGMENTS = """\
from rfmkit import rfm_segment_summary

SIX = _six_segment_code()

summary = rfm_segment_summary(segments)
""" + SIX_ORDER_PRINT

GS_DATA = """\
import pandas as pd
from rfmkit import load_customers, load_orders

orders = load_orders()
customers = load_customers()

print("orders", orders.shape)
print(orders.head(5).to_string(index=False))
print("customers", customers.shape)
print(customers.head(5).to_string(index=False))
print(orders["customer_id"].nunique(), "customers with orders")
print(orders["order_date"].min().date(), "to", orders["order_date"].max().date())
"""

GS_ORDER = """\
from rfmkit import rfm_table_order

table = rfm_table_order(
    orders[["customer_id", "order_date", "revenue"]],
    customer_id="customer_id",
    order_date="order_date",
    revenue="revenue",
    analysis_date=pd.Timestamp("2026-01-01"),
)

print(
    table.rfm[
        [
            "customer_id",
            "recency_days",
            "transaction_count",
            "amount",
            "rfm_score",
        ]
    ]
    .head(5)
    .to_string(index=False)
)
"""

GS_THRESHOLD = """\
print(
    table.threshold[
        ["recency_lower", "recency_upper", "frequency_lower", "frequency_upper"]
    ].to_string(index=False)
)
print()
print(table.threshold[["monetary_lower", "monetary_upper"]].to_string(index=False))
"""

GS_CUSTOMER = """\
from rfmkit import rfm_table_customer

customer_rows = (
    orders.groupby("customer_id", as_index=False)
    .agg(
        n_transactions=("revenue", "size"),
        recency_date=("order_date", "max"),
        total_revenue=("revenue", "sum"),
    )
)

customer_table = rfm_table_customer(
    customer_rows,
    customer_id="customer_id",
    n_transactions="n_transactions",
    recency="recency_date",
    total_revenue="total_revenue",
    analysis_date=pd.Timestamp("2026-01-01"),
)

print(
    customer_table.rfm[
        [
            "customer_id",
            "recency_score",
            "frequency_score",
            "monetary_score",
            "rfm_score",
        ]
    ]
    .head(3)
    .to_string(index=False)
)
print()
print(
    customer_table.rfm[["customer_id", "recency_date"]]
    .head(3)
    .to_string(index=False)
)
"""

GS_SEGMENT = """\
SIX = _six_segment_code()

print(segments["segment"].value_counts().to_string())
"""

GS_SUMMARY = """\
from rfmkit import rfm_segment_summary

summary = rfm_segment_summary(segments)
""" + SIX_ORDER_PRINT

GS_SEGMENT10 = """\
from rfmkit import rfm_segment

SEGMENTS = _segments_code()

print(segments["segment"].value_counts().to_string())
"""

GS_SUMMARY10 = """\
from rfmkit import rfm_segment_summary

classic_summary = rfm_segment_summary(segments)
print(classic_summary.to_string(index=False))
"""


GS_PLOT = """\
from rfmkit import rfm_plot_segment_summary

ax = rfm_plot_segment_summary(
    summary,
    metric="customers",
    sort=True,
)
print(type(ax).__name__)
ax.figure.savefig(
    "docs/assets/images/segment-summary.png",
    dpi=160,
    bbox_inches="tight",
    metadata={"Software": "rfmkit docs"},
)
"""


def main() -> None:
    os.chdir(ROOT)
    SNIPPETS.mkdir(parents=True, exist_ok=True)
    IMAGES.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.max_columns", 20)
    pd.set_option("display.width", 200)

    namespace: dict[str, Any] = {
        "load_customers": load_customers,
        "load_orders": load_orders,
        "rfm_table_order": rfm_table_order,
        "rfm_table_customer": rfm_table_customer,
        "rfm_segment": rfm_segment,
        "rfm_segment_summary": rfm_segment_summary,
        "rfm_plot_segment_summary": rfm_plot_segment_summary,
    }

    render("home_table", HOME_TABLE, namespace)
    render("home_segments", HOME_SEGMENTS, namespace)
    render("gs_data", GS_DATA, namespace)
    render("gs_order", GS_ORDER, namespace)
    render("gs_threshold", GS_THRESHOLD, namespace)
    render("gs_customer", GS_CUSTOMER, namespace)

    core = ["customer_id", "recency_days", "transaction_count", "rfm_score"]
    order_core = namespace["table"].rfm[core].reset_index(drop=True)
    customer_core = namespace["customer_table"].rfm[core].reset_index(drop=True)
    try:
        pd.testing.assert_frame_equal(order_core, customer_core, check_dtype=False)
    except AssertionError as exc:
        raise RuntimeError(
            "the order and customer paths scored different customers"
        ) from exc

    render("gs_segment", GS_SEGMENT, namespace)
    render("gs_summary", GS_SUMMARY, namespace)
    render_figure("gs_plot", GS_PLOT, namespace)
    render("gs_segment10", GS_SEGMENT10, namespace)
    render("gs_summary10", GS_SUMMARY10, namespace)
    write_changelog()

    print(f"wrote {len(list(SNIPPETS.glob('*.md')))} snippets and {IMAGE_NAME}")


if __name__ == "__main__":
    main()
