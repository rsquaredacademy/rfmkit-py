# Get started

This walk-through uses the bundled Lumaquill Online data: the simulated online
store of the fictional Lumaquill retail chain. It loads the two tables, scores
the orders two ways, labels the ten standard R `rfm` segments, summarises them
and draws the summary chart. Every printed block comes from
`tools/build_docs_examples.py`, so the numbers are real.

!!! note "Simulated data"
    Lumaquill Online is fictional. The company, the 1,000 customer names and
    the 5,149 orders are simulated, not real people or real transactions. The
    data is released under rfmkit's MIT licence and is generated
    deterministically by `tools/generate_lumaquill_online.py` from a plain
    customer-behaviour model: signup, a latent buying tier, a Poisson order
    process with seasonality, and churn. The RFM segments are not inputs to
    the generator; they emerge from that behaviour.

## Load the bundled data

`load_orders()` reads the committed `orders.csv` and `load_customers()` reads
`customers.csv`, both from the installed package.

--8<-- "_snippets/gs_data.md"

The orders table has 5,149 orders for 1,000 customers between 1 January 2024
and 31 December 2025. IDs are Lumaquill-style: customers `LQ-C-00001` and
orders `LQ-O-000001`. The customer table adds an invented name, a signup date
and an acquisition channel.

## Score one row per order

`rfm_table_order()` groups the orders by customer and scores each customer on
recency, frequency and monetary value. Pass only the three analysis columns so
the order id is not treated as extra customer metadata.

--8<-- "_snippets/gs_order.md"

`LQ-C-00001` last ordered 604 days before the analysis date and has 1 order
worth 29.90, so its RFM score is 111. `recency_days` is a whole-day integer
column, so it prints as `604`, not `604.0`.

## Read the score boundaries

`table.threshold` stores the display-only interval bounds built from type-7
quantiles, as R `rfm` 0.5.1 does. Ties can leave empty bins.

--8<-- "_snippets/gs_threshold.md"

Recency runs from 1 to 731 days and monetary value from 7.58 to 9,564.85. The
frequency cut points are uneven: most customers have one order, the next group
starts at three orders, and the top bin starts at 6 orders.

## Score one row per customer

`rfm_table_customer()` scores a table with one row per customer; this example
aggregates the orders first.

--8<-- "_snippets/gs_customer.md"

The customer path gives the same scores as the order path, and it keeps
`recency_date` as a trailing column because the recency input was a date.

## Assign segment labels

`rfm_segment()` applies rules in order and the first match wins. Each bound is
inclusive on both ends, and customers that no rule claims become `Others`.
These are R `rfm`'s ten standard segments and the thresholds from its vignette;
they are defined once here and reused by every example.

| Segment | Description | Recency score | Frequency score | Monetary score |
| --- | --- | --- | --- | --- |
| Champions | Bought recently, buy often and spend the most | 5 | 5 | 5 |
| Potential Loyalist | Recent customers, spent good amount, bought more than once | 3–5 | 3–5 | 2–5 |
| Loyal Customers | Spend good money. Responsive to promotions | 2–4 | 2–4 | 2–4 |
| Promising | Recent shoppers, but haven't spent much | 3–4 | 1–3 | 3–5 |
| New Customers | Bought more recently, but not often | 4–5 | 1–3 | 1–5 |
| Can't Lose Them | Made big purchases and often, but long time ago | 1–2 | 3–4 | 4–5 |
| At Risk | Spent big money, purchased often but long time ago | 1–2 | 2–5 | 4–5 |
| Need Attention | Above average recency, frequency & monetary values | 1–3 | 3–5 | 3–5 |
| About To Sleep | Below average recency, frequency & monetary values | 2–3 | 1–3 | 1–4 |
| Lost | Bought a long time ago, average amount spent | 1–1 | 1–5 | 1–5 |

Assign the labels with those rules.

--8<-- "_snippets/gs_segment.md"

The ten rules claim all 1,000 customers; no customer falls through to `Others`.

## Summarise the segments

`rfm_segment_summary()` counts customers and orders and adds up revenue, with
average order value rounded to two decimal places.

--8<-- "_snippets/gs_summary.md"

What the store owner learns:

- **Champions** are the engine: 90 customers (9.0%) place 2,137 orders and
  generate 158,266.50, an average order value of 74.06. They are recent, buy
  often and spend the most, so reward them and ask for reviews.
- **Potential Loyalist** is the largest recent group (320 customers, 1,850
  orders, an average order value of 57.45). A second-purchase nudge is worth
  more here than a blanket discount.
- **Loyal Customers** are a smaller, mid-value group: 72 customers spend
  8,787.36 at an average order value of 43.50. Their last order is often months
  old, so a win-back offer is cheaper than acquiring replacements.
- **New Customers** (84) bought recently and mostly once (85 orders in total);
  welcome them and make the second purchase easy.
- **At Risk** (21) and **Can't Lose Them** (30) are the high-value lapsed
  groups: 14.6 and 3.9 orders per customer and 17,927.99 and 8,599.50 of past
  revenue. This is the list to call first.
- **Lost** (148) and **About To Sleep** (177) are low-value groups: average
  order values of 40.18 and 37.84 and only 6,830.55 and 6,924.59 of revenue.
  Do not spend a large budget here.
- **Promising** (29) is small and one-off, but its baskets are large (average
  order value 95.55), so a second purchase is worth chasing.
- **Others** is empty: every customer matches one of the ten rules, so the
  standard segments do not leave a hidden high-value pocket outside them.

## Plot the summary

`rfm_plot_segment_summary()` draws a matplotlib bar chart and returns the
`Axes`, so you can add your own labels or save it to any format.

--8<-- "_snippets/gs_plot.md"

The chart sorts the bars by customer count: Potential Loyalist is first and
Champions fourth.

## Where next

The [reference](reference/index.md) documents every argument and the
[RFMTable](reference/rfmtable.md) result object.
