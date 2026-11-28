# Get started

This walk-through uses the bundled synthetic order history. It loads the data,
scores it two ways, labels segments, summarises them and draws the summary
chart. Every printed block comes from `tools/build_docs_examples.py`, so the
numbers are real.

## Load the bundled orders

`load_orders()` reads the committed `orders.csv` from the installed package.

--8<-- "_snippets/gs_data.md"

The table has 5,000 orders for 1,000 customers between 8 January 2024 and
28 December 2025.

## Score one row per order

`rfm_table_order()` groups the orders by customer and scores each customer on
recency, frequency and monetary value.

--8<-- "_snippets/gs_order.md"

C0001 last ordered 293 days before the analysis date and has five orders worth
304.19, so its scores are 2, 3 and 4 and its RFM score is 234.

## Read the score boundaries

`table.threshold` stores the display-only interval bounds built from type-7
quantiles, as R `rfm` 0.5.1 does.

--8<-- "_snippets/gs_threshold.md"

The recency bounds run from 4 to 673 days, the frequency bounds from 1 to 31
orders, and the monetary bounds from 11.07 to 1,470.76.

## Score one row per customer

`rfm_table_customer()` scores a table with one row per customer; this example
aggregates the orders first.

--8<-- "_snippets/gs_customer.md"

The customer path gives the same scores as the order path, and it keeps
`recency_date` as a trailing column because the recency input was a date.

## Assign segment labels

`rfm_segment()` applies rules in order and the first match wins. Each bound is
inclusive on both ends, and customers that no rule claims become `Others`.
These five rules are an example; change them for your own business.

| Segment | Recency score | Frequency score | Monetary score |
| --- | --- | --- | --- |
| Champions | 4–5 | 4–5 | 4–5 |
| Loyal customers | 3–5 | 3–5 | 3–5 |
| Potential loyalists | 3–5 | 1–3 | 1–3 |
| At risk | 1–2 | 3–5 | 3–5 |
| Hibernating | 1–2 | 1–2 | 1–2 |

Assign the labels with those rules.

--8<-- "_snippets/gs_segment.md"

The five rules claim 952 customers, and `Others` holds the remaining 48.

## Summarise the segments

`rfm_segment_summary()` counts customers and orders and adds up revenue, with
average order value rounded to two decimal places.

--8<-- "_snippets/gs_summary.md"

Champions has the highest revenue at 61,519.41, and `Others` has the highest
average order value at 50.54.

## Plot the summary

`rfm_plot_segment_summary()` draws a matplotlib bar chart and returns the
`Axes`, so you can add your own labels or save it to any format.

--8<-- "_snippets/gs_plot.md"

The chart sorts the bars by customer count, with Potential loyalists first and
Champions fifth.

## Where next

The [reference](reference/index.md) documents every argument and the
[RFMTable](reference/rfmtable.md) result object.
