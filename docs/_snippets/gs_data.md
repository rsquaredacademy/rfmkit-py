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
orders (8616, 4)
   order_id customer_id order_date  revenue
LQ-O-000001  LQ-C-00560 2024-01-04   199.61
LQ-O-000002  LQ-C-00189 2024-01-07   239.79
LQ-O-000003  LQ-C-00094 2024-01-08     4.55
LQ-O-000004  LQ-C-00189 2024-01-08   207.51
LQ-O-000005  LQ-C-00590 2024-01-10     3.64
customers (1000, 4)
customer_id      customer_name signup_date acquisition_channel
 LQ-C-00001     Willow Whitlow  2023-06-22         Paid Social
 LQ-C-00002       Vale Ashdown  2024-02-23         Marketplace
 LQ-C-00003      Elowen Nettle  2023-12-23               Email
 LQ-C-00004       Zora Juniper  2023-12-11         Paid Social
 LQ-C-00005 Hollis Bellweather  2024-07-14         Marketplace
1000 customers with orders
2024-01-04 to 2025-12-31
```
