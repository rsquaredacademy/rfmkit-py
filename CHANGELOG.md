# Changelog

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
- Deliberate differences from R `rfm` 0.5.1: whole-number bin validation,
  date-time columns rejected, constant metadata with `NA` kept, empty input
  returns a zero-row table, fractional counts rejected up front, int64 counts,
  and one-item bin lists rejected.
