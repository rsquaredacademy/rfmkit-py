# Get started

This walk-through uses the bundled Lumaquill Online data: the simulated online
store of the fictional Lumaquill retail chain. It loads the two tables, scores
the orders two ways and leads with the recommended six-segment scheme: the
recency score crossed with a combined frequency-monetary score. R `rfm`'s
classic ten segments follow as Example 2. Every printed block comes from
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

## Assign the six segments

The recommended scheme crosses the recency score with a combined
frequency-monetary score, `fm = round((F + M) / 2)`. R's `round()` rounds
halves to even and `numpy.round` matches it; on this data 341 customers sit
exactly on a half. The six rules cover all 25 R x FM cells exactly once, so
every customer lands in exactly one segment and there are no `Others`.

| Segment | Rule | Action |
| --- | --- | --- |
| Champions | R 4–5 and FM 4–5 | Reward them: early access, referrals; no discounts needed |
| Loyal | R 3 and FM 4–5, or R 4–5 and FM 3 | Cross-sell, loyalty perks, move them up to Champions |
| New / promising | R 4–5 and FM 1–2 | Onboarding and a second-purchase nudge |
| Needs attention | R 3 and FM 1–3 | A timely reminder and a light offer |
| At risk (high value) | R 1–2 and FM 3–5 | Win-back: personal outreach, the strongest offer |
| Lost / hibernating | R 1–2 and FM 1–2 | Low-cost reactivation, or suppress to save spend |

Build `fm` on the `rfm_table_order()` result and map (R, FM) to the segment with
a small `numpy.select` step.

--8<-- "_snippets/gs_segment.md"

`rfm_segment_summary()` takes the labelled frame and counts customers and
orders, adds up revenue and rounds average order value to two decimal places.

--8<-- "_snippets/gs_summary.md"

What the store owner learns:

- **Champions** are 239 customers (23.9%) and 57.5% of revenue: 162,543.16 in
  total, 680.10 per customer and an average order value of 60.97. Their last
  order is a median 18 days old, so reward them with early access and referrals
  rather than discounts.
- **Loyal** are 112 customers (11.2%) and 14.1% of revenue, 355.02 each, with a
  median last order 88 days ago. Cross-sell and give them a reason to move up
  to Champions.
- **New / promising** are 116 customers (11.6%) but only 2.8% of revenue; they
  bought recently (median 27.5 days) and their average order is 41.44. Onboard
  them and nudge the second purchase.
- **Needs attention** are 133 customers (13.3%) and 3.4% of revenue, with a
  median last order 151 days ago. A timely reminder and a light offer is the
  right spend.
- **At risk (high value)** are 159 customers (15.9%) and 17.6% of revenue:
  49,681.35 in total, 312.46 per customer, but their last order is a median
  391 days old, so most have already lapsed. This is the win-back list: personal
  outreach and the strongest offer.
- **Lost / hibernating** are the largest group at 241 customers (24.1%) but
  only 4.6% of revenue, 54.09 each and a median last order 472 days ago. Use
  low-cost reactivation, or suppress them to save spend.

Every segment is at least 11% of customers. Past value is concentrated in
Champions, Loyal and At risk (312–680 per customer); the other three are under
75 per customer, so each row carries one clear action.

## Plot the summary

`rfm_plot_segment_summary()` draws a matplotlib bar chart and returns the
`Axes`, so you can add your own labels or save it to any format.

--8<-- "_snippets/gs_plot.md"

The chart sorts the bars by customer count: Lost / hibernating is first (241)
and Champions second (239); Loyal is last (112).

## Example 2: R rfm's standard segments

R `rfm`'s vignette defines ten segments on the three separate score boxes, and
`rfm_segment()` applies them in order with the first match winning. The ten
rules overlap in 58 of the 125 R x F x M score cells, so list order matters:
"Potential Loyalist" covers many high-frequency, high-monetary customers
because it is listed second with a wide box (R 3–5, F 3–5, M 2–5). Ten cells match
no rule at all; customers there become `Others` (none in this data). Each bound
below is inclusive on both ends.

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

--8<-- "_snippets/gs_segment10.md"

The ten rules claim all 1,000 customers; no customer falls through to `Others`.

--8<-- "_snippets/gs_summary10.md"

What the store owner learns:

- **Champions** are the engine: 72 customers (7.2%) place 1,254 orders and
  generate 82,599.64, an average order value of 65.87 and 1,147.22 per
  customer. They ordered recently (median 6 days, at most 19) and average 17.4
  orders each over the two years, so reward them and ask for reviews.
- **Potential Loyalist** is the largest recent group (320 customers, 2,260
  orders, an average order value of 54.45, 123,046.02 in revenue). Their last
  order is a median 40 days old, so they are the real growth pool: a
  second-purchase nudge is worth more here than a blanket discount.
- **Loyal Customers** are a smaller, mid-value group: 157 customers spend
  23,220.46 at an average order value of 45.00, which is 147.90 per customer.
  Their last order is a median 277 days old (about nine months). Potential
  Loyalist is listed second and its wide box (recency 3–5, frequency 3–5,
  monetary 2–5) claims many high-value customers before later rules see them;
  Loyal Customers (recency 2–4, frequency 2–4, monetary 2–4) is what is left —
  mid-value customers who have been quiet for around nine months. That is why
  they earn less per customer than Potential Loyalist (384.52) and At Risk
  (622.07).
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

## Where next

The [reference](reference/index.md) documents every argument and the
[RFMTable](reference/rfmtable.md) result object.
