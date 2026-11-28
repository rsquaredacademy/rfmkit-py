# Reference

The public API keeps the R `rfm` 0.5.1 names. Each page is built from the
function or class docstring, so the arguments and return values match the
installed code. The [Get started](../get-started.md) page has runnable examples
with real output for every function.

| Object | Purpose |
| --- | --- |
| [`load_orders()`](load-orders.md) | Load the bundled Lumaquill Online order table. |
| [`load_customers()`](load-customers.md) | Load the matching customer table. |
| [`rfm_table_order()`](rfm-table-order.md) | Score one row per order. |
| [`rfm_table_customer()`](rfm-table-customer.md) | Score one row per customer. |
| [`rfm_segment()`](rfm-segment.md) | Assign segment labels to scored customers. |
| [`rfm_segment_summary()`](rfm-segment-summary.md) | Summarise customers, orders, revenue and average order value by segment. |
| [`rfm_plot_segment_summary()`](rfm-plot-segment-summary.md) | Draw the segment-summary bar chart. |
| [`RFMTable`](rfmtable.md) | The frozen result object returned by both scoring functions. |
