# rfmkit

rfmkit scores customers by recency, frequency and monetary value and turns
those scores into segments, for marketing analysts and R learners who want the
same numbers as the R [`rfm`](https://rfm.rsquaredacademy.com) package in pure
pandas and matplotlib (no compiled code, so it also runs in Pyodide).

## Install

```bash
pip install rfmkit
```

Python 3.11+ with pandas 2.2+, numpy and matplotlib.

## Example

```python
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

print(table.rfm.head(3).to_string(index=False))
```

```text
customer_id  recency_days  transaction_count    amount  recency_score  frequency_score  monetary_score  rfm_score
 LQ-C-00001           604                  1     50.64              1                1               2        112
 LQ-C-00002           533                  1    107.59              1                1               3        113
 LQ-C-00003            56                  4     96.06              4                3               3        433
```

Segment the scored customers with R rfm's ten standard segments and summarise
the result. The thresholds are the ones in the R rfm vignette; the full table
is on the [Get started](https://rfmkit.rsquaredacademy.com/get-started/)
page.

```python
from rfmkit import rfm_segment, rfm_segment_summary

segments = rfm_segment(
    table,
    segment_names=[
        "Champions", "Potential Loyalist", "Loyal Customers", "Promising",
        "New Customers", "Can't Lose Them", "At Risk", "Need Attention",
        "About To Sleep", "Lost",
    ],
    recency_lower=[5, 3, 2, 3, 4, 1, 1, 1, 2, 1],
    recency_upper=[5, 5, 4, 4, 5, 2, 2, 3, 3, 1],
    frequency_lower=[5, 3, 2, 1, 1, 3, 2, 3, 1, 1],
    frequency_upper=[5, 5, 4, 3, 3, 4, 5, 5, 3, 5],
    monetary_lower=[5, 2, 2, 3, 1, 4, 4, 3, 1, 1],
    monetary_upper=[5, 5, 4, 5, 5, 5, 5, 5, 4, 5],
)
print(rfm_segment_summary(segments))
```

`rfmkit.load_orders()` ships Lumaquill Online, a simulated two-year order
history for 1,000 invented customers and 5,118 orders. `load_customers()` ships
the matching customer table. Lumaquill Online is a fictional company: the
people, names and orders are simulated, not real, and the data is released
under rfmkit's MIT licence. It is generated deterministically by
`tools/generate_lumaquill_online.py`. The generator models plain customer
behaviour — signup, a latent buying tier, a Poisson order process with
seasonality, and churn — so the RFM segments emerge from the data instead of
being targeted.

## Differences from R

rfmkit reproduces the numbers of R `rfm` 0.5.1, including its tie handling and
binning quirks. These are the deliberate differences:

- **Whole-number bin counts.** `recency_bins=5.5` raises `ValueError`; R accepts
  it and produces non-quintile cuts.
- **Date-time columns.** A date-time `order_date` or recency column raises
  `TypeError` naming the column; R silently computes a huge negative recency.
- **Fractional recency.** `recency_days` is an integer column, so a fractional
  day count raises `ValueError`; R keeps a fractional `recency_days`.
- **Constant extra columns with `NA`.** An extra order column is kept when its
  non-missing values are constant, even if one value is `NA`; R drops it.
- **Empty input.** Returns a zero-row table; R fails inside `findInterval`.
- **Fractional `n_transactions`.** Rejected up front with `ValueError`; R fails
  at the very end.
- **Counts above `2**31 - 1`.** Kept as int64; R coerces values above the int32
  range to `NA`.
- **One-item bin lists.** `frequency_bins=[5]` raises `ValueError`; it cannot
  clearly mean a bin count or a break point.
- **`rfm_segment` bound lengths.** Every `*_lower`/`*_upper` argument must have
  the same length as `segment_names`; a mismatch raises `ValueError` naming the
  argument. R recycles length-1 bounds, so later rules can silently receive
  `NA` and never match.

## Documentation

<https://rfmkit.rsquaredacademy.com>

### Documentation theme updates

The site uses the Rsquared Academy `rsatemplate` look in MkDocs Material. The
template's CSS, JavaScript, site-kit files and 404 source are vendored unchanged
under `docs/assets/rsatemplate/`; the MkDocs-specific mapping lives in
`docs/stylesheets/rsalook.css`. `docs/assets/rsatemplate/SOURCE` records the
rsatemplate repository and commit.

When rsatemplate changes:

1. Update your rsatemplate checkout and note the commit.
2. Vendor the new assets from that commit:

   ```bash
   python tools/sync_rsatemplate.py --source ../rsatemplate --commit <sha>
   python tools/sync_rsatemplate.py --source ../rsatemplate --commit <sha> --check
   ```

3. Rebuild the site with `mkdocs build --strict` and review the home page, a
   guide, a reference page and the 404 page at 1440 px and 390 px, light and
   dark, against the olsrr documentation site.
4. Commit the vendored files, the updated `SOURCE`, and any needed adjustment in
   `docs/stylesheets/rsalook.css`.

Never edit the vendored files by hand: the next sync overwrites them.

## Licence

MIT.
