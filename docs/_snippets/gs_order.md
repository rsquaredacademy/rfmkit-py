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
 LQ-C-00001           604                  1   29.90        111
 LQ-C-00002             7                  5  127.18        544
 LQ-C-00003           103                  1   36.49        411
 LQ-C-00004            57                  3  132.45        434
 LQ-C-00005           112                  3  199.52        334
```
