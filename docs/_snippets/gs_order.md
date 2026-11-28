```python
from rfmkit import rfm_table_order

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
      C0001         293.0                  5  304.19        234
      C0002         220.0                  3  138.87        322
      C0003         261.0                  2  161.62        213
      C0004         164.0                  2   94.58        412
      C0005         272.0                  5  178.91        233
```
