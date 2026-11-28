```python
from rfmkit import rfm_table_order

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
    .head(5)
    .to_string(index=False)
)
```

```text { .output }
customer_id  recency_days  transaction_count  amount  rfm_score
 LQ-C-00001           604                  1   50.64        112
 LQ-C-00002           533                  1  107.59        113
 LQ-C-00003            56                  4   96.06        433
 LQ-C-00004            57                  2  160.49        423
 LQ-C-00005            32                  6  406.72        445
```
