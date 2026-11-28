```python
from rfmkit import rfm_table_customer

customer_rows = (
    orders.groupby("customer_id", as_index=False)
    .agg(
        n_transactions=("revenue", "size"),
        recency_date=("order_date", "max"),
        total_revenue=("revenue", "sum"),
    )
)

customer_table = rfm_table_customer(
    customer_rows,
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
print(
    customer_table.rfm[["customer_id", "recency_date"]]
    .head(3)
    .to_string(index=False)
)
```

```text { .output }
customer_id  recency_score  frequency_score  monetary_score  rfm_score
 LQ-C-00001              1                1               1        111
 LQ-C-00002              5                4               4        544
 LQ-C-00003              4                1               1        411

customer_id recency_date
 LQ-C-00001   2024-05-07
 LQ-C-00002   2025-12-25
 LQ-C-00003   2025-09-20
```
