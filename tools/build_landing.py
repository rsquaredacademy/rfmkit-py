#!/usr/bin/env python3
"""Build the landing page's real-data flow and vendor the rfm hex sticker.

The landing page's "What it does" section is generated from the bundled
Lumaquill Online data with rfmkit itself, so every number on the page comes
from a fresh run.  The hero sticker is optimised from rfm's own
``hex_rfm.png``.

Run from the repository root::

    python tools/build_landing.py

``tools/build_site.py`` imports :func:`build_flow` and
:func:`vendor_hex_sticker` and calls them during the site build.  Running this
module directly only writes the vendored sticker under ``landing/assets/``.
"""

from __future__ import annotations

import html
import os
import sys
from pathlib import Path
from typing import Any

os.environ.setdefault("MPLBACKEND", "Agg")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from rfmkit import load_orders, rfm_segment_summary, rfm_table_order

ANALYSIS_DATE = pd.Timestamp("2026-01-01")
HEX_NAME = "hex-rfm.png"
HEX_SVG_NAME = "hex-rfm.svg"
HEX_WIDTH = 460  # about 2x the ~210 px desktop display width

# The recommended six segments: recency score x combined FM score.
SIX_NAMES = [
    "Champions",
    "Loyal",
    "New / promising",
    "Needs attention",
    "At risk (high value)",
    "Lost / hibernating",
]
SIX_RULES = [
    lambda r, fm: (r >= 4) & (fm >= 4),
    lambda r, fm: ((r == 3) & (fm >= 4)) | ((r >= 4) & (fm == 3)),
    lambda r, fm: (r >= 4) & (fm <= 2),
    lambda r, fm: (r == 3) & (fm <= 3),
    lambda r, fm: (r <= 2) & (fm >= 3),
    lambda r, fm: (r <= 2) & (fm <= 2),
]
SEGMENT_COLOURS = {
    "Champions": "#2563eb",
    "Loyal": "#0ea5e9",
    "New / promising": "#14b8a6",
    "Needs attention": "#f59e0b",
    "At risk (high value)": "#f97316",
    "Lost / hibernating": "#64748b",
}
# Two real customers, one at each end of the scored table.
EXAMPLE_CUSTOMERS = ("LQ-C-00008", "LQ-C-00001")


def _score() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Return (orders, scored+six-segment frame, segment summary)."""
    orders = load_orders()
    table = rfm_table_order(
        orders[["customer_id", "order_date", "revenue"]],
        "customer_id",
        "order_date",
        "revenue",
        ANALYSIS_DATE,
    )
    scored = table.rfm.copy()
    scored["fm"] = np.round(
        (scored["frequency_score"] + scored["monetary_score"]) / 2
    ).astype(int)
    recency = scored["recency_score"]
    fm = scored["fm"]
    conditions = [rule(recency, fm) for rule in SIX_RULES]
    scored["segment"] = np.select(conditions, SIX_NAMES, default="")
    if not (scored["segment"] != "").all():
        raise RuntimeError("the six-segment rules left an unassigned customer")
    return orders, scored, rfm_segment_summary(scored)


def _choose_customers(scored: pd.DataFrame) -> pd.DataFrame:
    """Pick the two example customers, preferring the stated Lumaquill IDs."""
    chosen = scored[scored["customer_id"].isin(EXAMPLE_CUSTOMERS)]
    if len(chosen) != len(EXAMPLE_CUSTOMERS):
        champions = scored[scored["segment"] == "Champions"]
        lost = scored[scored["segment"] == "Lost / hibernating"]
        if champions.empty or lost.empty:
            raise RuntimeError("example customers are missing from the scored data")
        chosen = pd.concat(
            [
                champions.sort_values(
                    ["transaction_count", "amount"], ascending=False
                ).head(1),
                lost.sort_values("customer_id").head(1),
            ]
        )
    return chosen.sort_values("rfm_score", ascending=False)


def _order_rows(
    orders: pd.DataFrame, customer_id: str, limit: int
) -> list[dict[str, str]]:
    rows = (
        orders[orders["customer_id"] == customer_id]
        .sort_values("order_date", ascending=False)
        .head(limit)
    )
    return [
        {
            "customer_id": str(row.customer_id),
            "order_date": row.order_date.date().isoformat(),
            "revenue": f"{row.revenue:.2f}",
        }
        for row in rows.itertuples(index=False)
    ]


def _share(value: float, total: float) -> str:
    return f"{100.0 * value / total:.1f}%"


def _draw_chart(summary: pd.DataFrame, colours: dict[str, str], target: Path) -> None:
    """Small horizontal revenue-share chart in the landing card's palette."""
    total = float(summary["revenue"].sum())
    data = summary.assign(
        share=100.0 * summary["revenue"] / total,
    ).sort_values("share", ascending=True, kind="mergesort")

    fig, ax = plt.subplots(figsize=(4.5, 2.65), dpi=180)
    fig.patch.set_facecolor(colours["surface"])
    ax.set_facecolor(colours["surface"])
    positions = np.arange(len(data))
    ax.barh(
        positions,
        data["share"].to_numpy(dtype=float),
        color=colours["bar"],
        height=0.62,
    )
    ax.set_yticks(positions, labels=data["segment"].tolist())
    ax.tick_params(axis="y", labelsize=8.2, colors=colours["ink"], length=0)
    ax.set_xlim(0, max(10.0, float(data["share"].max()) * 1.28))
    ax.set_xticks([])
    ax.tick_params(axis="x", length=0)
    for spine in ("top", "right", "bottom"):
        ax.spines[spine].set_visible(False)
    ax.spines["left"].set_color(colours["line"])
    ax.grid(axis="x", color=colours["line"], linewidth=0.7, alpha=0.7)
    ax.set_axisbelow(True)
    for position, share in zip(positions, data["share"]):
        ax.text(
            float(share) + 0.6,
            position,
            f"{float(share):.1f}%",
            va="center",
            ha="left",
            fontsize=8.0,
            color=colours["ink"],
        )
    fig.subplots_adjust(left=0.36, right=0.96, top=0.97, bottom=0.06)
    fig.savefig(
        target,
        facecolor=fig.get_facecolor(),
        metadata={"Software": "rfmkit landing build"},
    )
    plt.close(fig)


def _chart_alt(summary: pd.DataFrame) -> str:
    total = float(summary["revenue"].sum())
    ordered = summary.set_index("segment").loc[SIX_NAMES]
    values = ", ".join(
        f"{name} {_share(float(row.revenue), total)}"
        for name, row in ordered.iterrows()
    )
    return f"Revenue share by segment: {values}."


def _flow_html(
    orders: pd.DataFrame,
    scored: pd.DataFrame,
    summary: pd.DataFrame,
    chosen: pd.DataFrame,
) -> str:
    total_orders = len(orders)
    total_customers = len(scored)
    shares = summary.set_index("segment")["customers"]
    chart_alt = html.escape(_chart_alt(summary), quote=True)

    order_rows: list[dict[str, str]] = []
    for customer_id in chosen["customer_id"]:
        order_rows.extend(
            _order_rows(
                orders,
                customer_id,
                2 if customer_id == chosen.iloc[0]["customer_id"] else 1,
            )
        )
    order_rows = order_rows[:4]

    table = "\n".join(
        "          <tr>"
        f"<td>{html.escape(row['customer_id'])}</td>"
        f"<td>{row['order_date']}</td>"
        f"<td>{row['revenue']}</td>"
        "</tr>"
        for row in order_rows
    )

    customer_rows = []
    for row in chosen.itertuples(index=False):
        customer_rows.append(
            '          <div class="rsa-flow-cust">'
            f'<code class="rsa-flow-cust-id">{html.escape(str(row.customer_id))}</code>'
            f'<span class="rsa-flow-score"><b>R</b>{int(row.recency_score)}</span>'
            f'<span class="rsa-flow-score"><b>F</b>{int(row.frequency_score)}</span>'
            f'<span class="rsa-flow-score"><b>M</b>{int(row.monetary_score)}</span>'
            '<span class="rsa-flow-arrow-inline" aria-hidden="true">&rarr;</span>'
            f'<span class="rsa-flow-rfm">{int(row.rfm_score)}</span>'
            f'<span class="rsa-flow-seg-name">{html.escape(str(row.segment))}</span>'
            "</div>"
        )

    segment_rows = []
    for name in SIX_NAMES:
        customers = int(shares.loc[name])
        segment_rows.append(
            '          <li class="rsa-seg-chip">'
            f'<span class="rsa-seg-dot" style="--seg-dot: {SEGMENT_COLOURS[name]}" aria-hidden="true"></span>'
            f'<span class="rsa-seg-name">{html.escape(name)}</span>'
            f"<b>{_share(customers, total_customers)}</b>"
            "</li>"
        )

    return f"""\
      <div class="rsa-flow">
        <section class="rsa-flow-step" aria-labelledby="rsa-flow-orders">
          <p class="rsa-flow-step-label" id="rsa-flow-orders"><span class="rsa-flow-num" aria-hidden="true">1</span> Orders</p>
          <table class="rsa-flow-table">
            <thead>
              <tr><th scope="col">customer_id</th><th scope="col">order_date</th><th scope="col">revenue</th></tr>
            </thead>
            <tbody>
{table}
            </tbody>
          </table>
          <p class="rsa-flow-meta">{len(order_rows)} of {total_orders:,} Lumaquill Online orders</p>
        </section>

        <div class="rsa-flow-arrow" aria-hidden="true">&darr;</div>

        <section class="rsa-flow-step" aria-labelledby="rsa-flow-scores">
          <p class="rsa-flow-step-label" id="rsa-flow-scores"><span class="rsa-flow-num" aria-hidden="true">2</span> R / F / M scores</p>
          <div class="rsa-flow-customers">
{chr(10).join(customer_rows)}
          </div>
          <p class="rsa-flow-meta">R, F, M scores &rarr; rfm_score</p>
        </section>

        <div class="rsa-flow-arrow" aria-hidden="true">&darr;</div>

        <section class="rsa-flow-step" aria-labelledby="rsa-flow-segments">
          <p class="rsa-flow-step-label" id="rsa-flow-segments"><span class="rsa-flow-num" aria-hidden="true">3</span> Segments</p>
          <div class="rsa-flow-seg-body">
            <ul class="rsa-seg-chips" aria-label="Customer share by segment (rfmkit example)">
{chr(10).join(segment_rows)}
            </ul>
            <figure class="rsa-flow-chart">
              <img class="rsa-flow-chart-light" src="assets/flow-revenue-light.png" alt="{chart_alt}" width="810" height="477" loading="lazy">
              <img class="rsa-flow-chart-dark" src="assets/flow-revenue-dark.png" alt="{chart_alt}" width="810" height="477" loading="lazy">
              <figcaption>Revenue share by segment</figcaption>
            </figure>
          </div>
          <p class="rsa-flow-meta">rfmkit's recommended six segments on this data</p>
        </section>
      </div>
"""


def build_flow(asset_dir: Path) -> dict[str, Any]:
    """Score the bundled data, write the charts, and return the flow markup."""
    orders, scored, summary = _score()
    chosen = _choose_customers(scored)
    asset_dir.mkdir(parents=True, exist_ok=True)
    _draw_chart(
        summary,
        {
            "surface": "#f6f8fc",
            "ink": "#0f172a",
            "line": "#e2e8f0",
            "bar": "#2563eb",
        },
        asset_dir / "flow-revenue-light.png",
    )
    _draw_chart(
        summary,
        {
            "surface": "#111a2e",
            "ink": "#e8edf5",
            "line": "#1f2a40",
            "bar": "#60a5fa",
        },
        asset_dir / "flow-revenue-dark.png",
    )
    return {
        "html": _flow_html(orders, scored, summary, chosen),
        "summary": summary,
        "customers": chosen,
        "orders": len(orders),
    }


def _rfm_repo_dir() -> Path:
    candidates = []
    declared = os.environ.get("RFM_REPO_DIR")
    if declared:
        candidates.append(Path(declared))
    candidates.extend(
        (
            ROOT.parents[1] / "marketing" / "rfm",
            Path("F:/R/Packages/marketing/rfm"),
        )
    )
    for candidate in candidates:
        candidate = candidate.expanduser().resolve()
        if (candidate / ".git").exists():
            return candidate
    raise SystemExit(
        "rfm checkout not found; set RFM_REPO_DIR to a clone of "
        "https://github.com/rsquaredacademy/rfm"
    )


def vendor_hex_sticker(target_dir: Path) -> Path:
    """Write a web-sized, transparent copy of rfm's hex sticker.

    rfm has no hex SVG (searched man/figures, pkgdown and inst), so the PNG is
    resized to about twice its landing-page display width and quantised.  The
    source PNG is only read.
    """
    repository = _rfm_repo_dir()
    svg = next(
        (
            path
            for folder in (
                repository,
                repository / "man" / "figures",
                repository / "pkgdown",
                repository / "inst",
            )
            if folder.is_dir()
            for path in sorted(folder.glob("*hex*.svg"))
        ),
        None,
    )
    source = repository / "hex_rfm.png"
    if not source.exists():
        source = repository / "docs" / "hex_rfm.png"
    if not source.exists():
        raise SystemExit(f"hex sticker not found in {repository}")

    # Pillow is only needed to re-vendor the committed asset, not to build the
    # site; the docs extra does not install it.
    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover - build-environment guard
        raise SystemExit(
            "Pillow is required to re-vendor the hex sticker: pip install Pillow"
        ) from exc

    target_dir.mkdir(parents=True, exist_ok=True)
    with Image.open(source) as image:
        image = image.convert("RGBA")
        image = image.crop(image.getbbox())
        height = round(image.height * HEX_WIDTH / image.width)
        image = image.resize((HEX_WIDTH, height), Image.LANCZOS)
        # Flat colours and anti-aliased edges survive a 256-colour palette;
        # the transparent corners stay transparent.
        image = image.quantize(
            colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE
        )
        target = target_dir / HEX_NAME
        image.save(target, optimize=True)

    if svg is not None:
        (target_dir / HEX_SVG_NAME).write_bytes(svg.read_bytes())
    return target


def main() -> int:
    target = vendor_hex_sticker(ROOT / "landing" / "assets")
    print(f"wrote {target} ({target.stat().st_size:,} bytes)")
    svg = target.with_name(HEX_SVG_NAME)
    if svg.exists():
        print(f"wrote {svg}")
    else:
        print("no hex SVG in the rfm repository; using the PNG")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
