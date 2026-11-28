# Differences from R

rfmkit reproduces the numbers of R `rfm` 0.5.1, including its tie handling and
binning quirks. These are the deliberate differences.

- **Whole-number bin counts.** `recency_bins=5.5` raises `ValueError`; R
  accepts it and produces non-quintile cuts.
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
