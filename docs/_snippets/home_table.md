```python
import pandas as pd
from rfmkit import load_orders, rfm_table_order

orders = load_orders()
table = rfm_table_order(
    orders[["customer_id", "order_date", "revenue"]],
    customer_id="customer_id",
    order_date="order_date",
    revenue="revenue",
    analysis_date=pd.Timestamp("2026-01-01"),
)

print(
    table.rfm[
        [
            "customer_id",
            "recency_days",
            "transaction_count",
            "amount",
            "rfm_score",
        ]
    ]
    .head(3)
    .to_string(index=False)
)
```

```text { .output }
customer_id  recency_days  transaction_count   amount  rfm_score
 LQ-C-00001             3                 76 20499.06        555
 LQ-C-00002           428                 10   885.30        255
 LQ-C-00003           180                  6   708.45        345
```
