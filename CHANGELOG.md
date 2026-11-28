# Changelog

## Unreleased

- Documentation now leads with a six-segment scheme: the recency score crossed
  with a combined frequency-monetary score, `FM = round((F + M) / 2)`. The six
  rules cover all 25 R x FM cells exactly once, so there are no overlaps and no
  `Others`. R `rfm`'s classic ten segments move to Example 2, with a note on
  their overlapping rules and order dependence. No public API change.

## 0.1.1

- The project links (source code, issues) now point to the package's public repository, github.com/rsquaredacademy/rfmkit-py.
- Documentation site at rfmkit.rsquaredacademy.com.
- `recency_days` is an integer column: `int64` when every recency is present
  and pandas nullable `Int64` when any recency is missing, like the score
  columns. Values are unchanged because they are whole days.
- Bundled data replaced by Lumaquill Online, the fictional store used in the
  package videos: `load_orders()` now has an `order_id` column and
  `load_customers()` ships invented names, signup dates and acquisition
  channels. The data is simulated, the company is fictional, and it is
  released under the package's MIT licence.
- Every example uses R `rfm`'s ten standard segments with the vignette
  thresholds, including `rfm_segment_summary()` for all ten segments plus
  `Others`.
- Lumaquill Online is now a plain customer-behaviour simulation: signup dates
  across 2023-2025, a latent light/regular/heavy tier, a Poisson order process
  with monthly seasonality and customer churn. RFM segments are not inputs and
  are not steered; they emerge from the generated behaviour.
- The order-rate noise is now Gamma with shape 2.5, and the tier rates are
  steadier, so the busiest customer places about 42 orders over the two years
  (at most 7 in a month) instead of an implausible 107.
- The segment readings explain R's rule order for Promising and Loyal
  Customers, and flag that R's Need Attention description does not match the
  lapsed customers the rule collects in this data.

## 0.1.0

- First release.
- `rfm_table_order()` and `rfm_table_customer()` score customer tables with
  R `rfm` 0.5.1 parity: type-7 quantiles, `findInterval`-style intervals,
  right-closed automatic bins and lower-inclusive custom breaks. Ties leave
  empty bins, exactly as in R.
- `RFMTable` frozen result object with `.rfm`, `.threshold`, `.analysis_date`
  and the three bin specifications.
- `rfm_segment()` (first match wins, inclusive bounds, `"Others"`) and
  `rfm_segment_summary()` (customers, orders, revenue, aov rounded to 2 dp).
- `rfm_plot_segment_summary()` draws a matplotlib bar chart and returns the
  `Axes`; pass `ax=` to draw into your own figure.
- Bundled synthetic orders data via `rfmkit.load_orders()`.
- `rfm_score` is now an integer column: `int64` when every score is present
  and pandas nullable `Int64` when any score is missing, matching the three
  component score columns. The printed values are unchanged.
- Audit round 1 fixes: `aov` rounds exactly like R 4.x (the nearer two-decimal
  candidate), flipped charts put their limits on the value axis, unused
  categories of a categorical customer id are dropped, the customer/date path
  keeps its source date column, and the release workflow runs the test suite.
  `py.typed` is shipped and the licence metadata uses PEP 639.
- Deliberate differences from R `rfm` 0.5.1: whole-number bin validation,
  date-time columns rejected, constant metadata with `NA` kept, empty input
  returns a zero-row table, fractional counts rejected up front, int64 counts,
  one-item bin lists rejected, and `rfm_segment` bounds must match
  `segment_names` (R recycles length-1 bounds).
