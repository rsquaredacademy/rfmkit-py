# Get started

This walk-through uses the bundled Lumaquill Online data: the simulated online
store of the fictional Lumaquill retail chain. It loads the two tables, scores
the orders two ways, labels the ten standard R `rfm` segments, summarises them
and draws the summary chart. Every printed block comes from
`tools/build_docs_examples.py`, so the numbers are real.

!!! note "Simulated data"
    Lumaquill Online is fictional. The company, the 1,000 customer names and
    the 5,118 orders are simulated, not real people or real transactions. The
    data is released under rfmkit's MIT licence and is generated
    deterministically by `tools/generate_lumaquill_online.py` from a plain
    customer-behaviour model: signup, a latent buying tier, a Poisson order
    process with seasonality, and churn. The RFM segments are not inputs to
    the generator; they emerge from that behaviour.

## Load the bundled data

`load_orders()` reads the committed `orders.csv` and `load_customers()` reads
`customers.csv`, both from the installed package.

--8<-- "_snippets/gs_data.md"

The orders table has 5,118 orders for 1,000 customers between 1 January 2024
and 31 December 2025. IDs are Lumaquill-style: customers `LQ-C-00001` and
orders `LQ-O-000001`. The customer table adds an invented name, a signup date
and an acquisition channel.

## Score one row per order

`rfm_table_order()` groups the orders by customer and scores each customer on
recency, frequency and monetary value. Pass only the three analysis columns so
the order id is not treated as extra customer metadata.

--8<-- "_snippets/gs_order.md"

`LQ-C-00001` last ordered 604 days before the analysis date and has 1 order
worth 50.64, so its RFM score is 112. `recency_days` is a whole-day integer
column, so it prints as `604`, not `604.0`.

## Read the score boundaries

`table.threshold` stores the display-only interval bounds built from type-7
quantiles, as R `rfm` 0.5.1 does. Ties can leave empty bins.

--8<-- "_snippets/gs_threshold.md"

Recency runs from 1 to 723 days and monetary value from 12.15 to 3,535.20. The
frequency cut points are uneven: most customers have one order, the next group
starts at two orders, then four, and the top bin starts at seven orders.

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
| Promising | Recent shoppers; the rule needs a monetary score of 3–5, so only large first baskets qualify | 3–4 | 1–3 | 3–5 |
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

- **Champions** are the engine: 72 customers (7.2%) place 1,254 orders and
  generate 82,599.64, an average order value of 65.87 and 1,147.22 per
  customer. They ordered within the last week (median 6 days) and average 17.4
  orders each over the two years, so reward them and ask for reviews.
- **Potential Loyalist** is the largest recent group (320 customers, 2,260
  orders, an average order value of 54.45, 123,046.02 in revenue). Their last
  order is a median 40 days old, so they are the real growth pool: a
  second-purchase nudge is worth more here than a blanket discount.
- **Loyal Customers** are a smaller, mid-value group: 157 customers spend
  23,220.46 at an average order value of 45.00, which is 147.90 per customer.
  Their last order is a median 277 days old (about nine months). R checks
  Potential Loyalist first, and its recency 3–5, frequency 3–5, monetary 2–5
  rule takes the recent frequent buyers; Loyal Customers (recency 2–4,
  frequency 2–4, monetary 2–4) is what is left — mid-value customers who have
  been quiet for around nine months. That is why they earn less per customer
  than Potential Loyalist (384.52) and At Risk (622.07).
- **New Customers** (77) bought recently and mostly once (98 orders in total);
  their first order is a median 34 days old. Welcome them and make the second
  purchase easy.
- **At Risk** (34) and **Can't Lose Them** (32) are the high-value lapsed
  groups: 10.6 and 5.3 orders per customer and 21,150.47 and 10,691.44 of past
  revenue, with a median last order 348 and 486 days ago. This is the list to
  call first.
- **Lost** (144) and **About To Sleep** (131) are low-value groups: average
  order values of 36.12 and 38.24 and only 7,331.45 and 5,507.18 of revenue.
  Lost customers last ordered a median 563 days ago, About To Sleep 233 days.
  Do not spend a large budget here.
- **Promising** (6) is small and one-off: each has one order, a median 78 days
  (about two and a half months) before the analysis date, and an average order
  value of 104.30. The basket is large because R's Promising rule requires a
  monetary score of 3 or more — an amount of at least 91.02 in this data — so
  only customers whose first basket was big qualify; "recent" is relative. A
  second purchase is still worth chasing.
- **Need Attention** (27) is another lapsed group: 3.96 orders per customer,
  an average order value of 33.60, 3,594.93 in revenue, and a median last
  order 559 days (about 18 months) ago. R's description says "above average
  recency", but in this data the label comes from R's score ranges (recency
  1–3, frequency 3–5, monetary 3–5), and these customers have not ordered for
  a year and a half.
- **Others** is empty: every customer matches one of the ten rules, so the
  standard segments do not leave a hidden high-value pocket outside them.

## Plot the summary

`rfm_plot_segment_summary()` draws a matplotlib bar chart and returns the
`Axes`, so you can add your own labels or save it to any format.

--8<-- "_snippets/gs_plot.md"

The chart sorts the bars by customer count: Potential Loyalist is first and
Champions sixth.

## Where next

The [reference](reference/index.md) documents every argument and the
[RFMTable](reference/rfmtable.md) result object.
