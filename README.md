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

Lead with the recommended six segments: the recency score crossed with a
combined frequency-monetary score, `fm = round((F + M) / 2)`. R `round()`
rounds halves to even, and `numpy.round` matches it. The six rules cover all 25
R x FM cells exactly once, so every customer lands in one segment and there are
no `Others`.

```python
import numpy as np
from rfmkit import rfm_segment_summary

segments = table.rfm.copy()
segments["fm"] = np.round(
    (segments["frequency_score"] + segments["monetary_score"]) / 2
).astype(int)

r, fm = segments["recency_score"], segments["fm"]
segments["segment"] = np.select(
    [
        (r >= 4) & (fm >= 4),                             # Champions
        ((r == 3) & (fm >= 4)) | ((r >= 4) & (fm == 3)),  # Loyal
        (r >= 4) & (fm <= 2),                             # New / promising
        (r == 3) & (fm <= 3),                             # Needs attention
        (r <= 2) & (fm >= 3),                             # At risk (high value)
        (r <= 2) & (fm <= 2),                             # Lost / hibernating
    ],
    [
        "Champions", "Loyal", "New / promising", "Needs attention",
        "At risk (high value)", "Lost / hibernating",
    ],
    default="",
)

print(rfm_segment_summary(segments).to_string(index=False))
```

```text
             segment  customers  orders   revenue   aov
At risk (high value)        159     965  49681.35 51.48
           Champions        239    2666 162543.16 60.97
  Lost / hibernating        241     339  13035.42 38.45
               Loyal        112     711  39762.22 55.92
     Needs attention        133     247   9553.46 38.68
     New / promising        116     190   7873.29 41.44
```

The full rule table, the store-owner readings and the chart are on the
[Get started](https://rfmkit.rsquaredacademy.com/py/get-started/) page. R
`rfm`'s classic ten segments are kept there as Example 2.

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

<https://rfmkit.rsquaredacademy.com/py/>

The documentation is the Python section of the rfmkit site. The site root
(<https://rfmkit.rsquaredacademy.com/>) is the landing page; `/r/` is reserved
for the R package documentation.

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
