---
hide:
  - toc
---

# rfmkit

## Overview

rfmkit scores customers by recency, frequency and monetary value and turns
those scores into segments, for marketing analysts and R learners who want the
same numbers as the R [`rfm`](https://rfm.rsquaredacademy.com) package in pure
pandas and matplotlib (no compiled code, so it also runs in Pyodide).

## Install

Install the package with pip.

```bash
pip install rfmkit
```

rfmkit needs Python 3.11+ with pandas 2.2+, numpy and matplotlib.

## Quick example

Score the bundled orders with `rfm_table_order()`.

--8<-- "_snippets/home_table.md"

The first three customers have RFM scores 112, 113 and 433; the component
scores run recency, frequency and monetary, then `rfm_score` combines them.
`recency_days` is a whole-day integer column.

Then label customers with the recommended six segments: the recency score
crossed with a combined frequency-monetary score,
`fm = round((F + M) / 2)`. R's `round()` rounds halves to even and
`numpy.round` matches it. The six rules cover all 25 R x FM cells exactly once,
so every customer lands in one segment and there are no `Others`.

| Segment | Rule | Action |
| --- | --- | --- |
| Champions | R 4–5 and FM 4–5 | Reward them: early access, referrals; no discounts needed |
| Loyal | R 3 and FM 4–5, or R 4–5 and FM 3 | Cross-sell, loyalty perks, move them up to Champions |
| New / promising | R 4–5 and FM 1–2 | Onboarding and a second-purchase nudge |
| Needs attention | R 3 and FM 1–3 | A timely reminder and a light offer |
| At risk (high value) | R 1–2 and FM 3–5 | Win-back: personal outreach, the strongest offer |
| Lost / hibernating | R 1–2 and FM 1–2 | Low-cost reactivation, or suppress to save spend |

--8<-- "_snippets/home_segments.md"

The six segments claim all 1,000 customers, and every one is at least 11% of
the customer base. A store-owner reading of the table:

- **Champions** are 23.9% of customers but 57.5% of revenue, 680.10 each, and
  ordered a median 18 days ago. Reward them; they do not need a discount.
- **Loyal** are 11.2% of customers and 14.1% of revenue, 355.02 each, median 88
  days. Cross-sell and move them up to Champions.
- **New / promising** are 11.6% of customers but only 2.8% of revenue, with a
  41.44 average order and a median 27.5 days since the last order. Onboard
  them and ask for the second purchase.
- **Needs attention** are 13.3% of customers and 3.4% of revenue, median 151
  days. A timely reminder and a light offer is enough.
- **At risk (high value)** are 15.9% of customers and 17.6% of revenue, 312.46
  each, median 391 days. This is the win-back list to call first.
- **Lost / hibernating** are 24.1% of customers but 4.6% of revenue, median 472
  days. Use low-cost reactivation, or suppress them to save spend.

[Get started](get-started.md#assign-the-six-segments) gives the full readings
and the chart, and keeps R `rfm`'s [classic ten
segments](get-started.md#example-2-r-rfms-standard-segments) as a second
example for comparison.

## Next steps

- [Get started](get-started.md) walks through the bundled data and every
  function with real output.
- [Reference](reference/index.md) documents each function and `RFMTable`.
- [Differences from R](differences-from-r.md) lists the deliberate departures
  from R `rfm` 0.5.1.
