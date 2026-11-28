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

print(
    table.rfm[
        [
            "customer_id",
            "recency_score",
            "frequency_score",
            "monetary_score",
            "rfm_score",
        ]
    ]
    .head(3)
    .to_string(index=False)
)
```

```text { .output }
customer_id  recency_score  frequency_score  monetary_score  rfm_score
      C0001              2                3               4        234
      C0002              3                2               2        322
      C0003              2                1               3        213
```
