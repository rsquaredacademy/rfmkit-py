```python
import pandas as pd
from rfmkit import load_orders

orders = load_orders()

print(orders.shape)
print(orders.head(5).to_string(index=False))
print(orders["customer_id"].nunique(), "customers")
print(orders["order_date"].min().date(), "to", orders["order_date"].max().date())
```

```text { .output }
(5000, 3)
customer_id order_date  revenue
      C0033 2024-01-08    75.88
      C0747 2024-01-08    33.55
      C0822 2024-01-15    46.08
      C0638 2024-01-19    45.78
      C0747 2024-01-19    34.33
1000 customers
2024-01-08 to 2025-12-28
```
