```python
from rfmkit import rfm_table_customer

customers = (
    orders.groupby("customer_id", as_index=False)
    .agg(
        n_transactions=("revenue", "size"),
        recency_date=("order_date", "max"),
        total_revenue=("revenue", "sum"),
    )
)

customer_table = rfm_table_customer(
    customers,
    customer_id="customer_id",
    n_transactions="n_transactions",
    recency="recency_date",
    total_revenue="total_revenue",
    analysis_date=pd.Timestamp("2026-01-01"),
)

print(
    customer_table.rfm[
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
print()
print(customer_table.rfm[["customer_id", "recency_date"]].head(3).to_string(index=False))
```

```text { .output }
customer_id  recency_score  frequency_score  monetary_score  rfm_score
      C0001              2                3               4        234
      C0002              3                2               2        322
      C0003              2                1               3        213

customer_id recency_date
      C0001   2025-03-14
      C0002   2025-05-26
      C0003   2025-04-15
```
