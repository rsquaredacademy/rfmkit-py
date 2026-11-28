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
    orders,
    customer_id="customer_id",
    order_date="order_date",
    revenue="revenue",
    analysis_date=pd.Timestamp("2026-01-01"),
)

print(table.rfm.head(3).to_string(index=False))
```

```text
customer_id  recency_days  transaction_count  amount  recency_score  frequency_score  monetary_score  rfm_score
      C0001         293.0                  5  304.19              2                3               4      234.0
      C0002         220.0                  3  138.87              3                2               2      322.0
      C0003         261.0                  2  161.62              2                1               3      213.0
```

Segment the scored customers and summarise the result:

```python
from rfmkit import rfm_segment, rfm_segment_summary

segments = rfm_segment(
    table,
    segment_names=["Champions"],
    recency_lower=[5], recency_upper=[5],
    frequency_lower=[5], frequency_upper=[5],
    monetary_lower=[5], monetary_upper=[5],
)
print(rfm_segment_summary(segments))
```

`rfmkit.datasets.load_orders()` ships a synthetic two-year order history for
1,000 customers and 5,000 orders.

## Documentation

<https://rfmkit.rsquaredacademy.com>

## Licence

MIT.
