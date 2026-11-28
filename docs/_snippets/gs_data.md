```python
import pandas as pd
from rfmkit import load_customers, load_orders

orders = load_orders()
customers = load_customers()

print("orders", orders.shape)
print(orders.head(5).to_string(index=False))
print("customers", customers.shape)
print(customers.head(5).to_string(index=False))
print(orders["customer_id"].nunique(), "customers with orders")
print(orders["order_date"].min().date(), "to", orders["order_date"].max().date())
```

```text { .output }
orders (5149, 4)
   order_id customer_id order_date  revenue
LQ-O-000001  LQ-C-00022 2024-01-01   100.90
LQ-O-000002  LQ-C-00062 2024-01-01    57.14
LQ-O-000003  LQ-C-00093 2024-01-01    30.21
LQ-O-000004  LQ-C-00538 2024-01-01    47.63
LQ-O-000005  LQ-C-00993 2024-01-01    33.73
customers (1000, 4)
customer_id customer_name signup_date acquisition_channel
 LQ-C-00001   Ulric Lumen  2024-05-07      Organic Search
 LQ-C-00002  Isolde Lumen  2025-09-04         Paid Social
 LQ-C-00003 Kestrel Umber  2025-09-20         Paid Social
 LQ-C-00004  Jory Kestrel  2025-09-05            Referral
 LQ-C-00005  Ulric Yarrow  2025-07-30      Organic Search
1000 customers with orders
2024-01-01 to 2025-12-31
```
