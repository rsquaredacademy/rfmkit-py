```python
from rfmkit import rfm_segment, rfm_segment_summary

segments = rfm_segment(
    table,
    segment_names=[
        "Champions",
        "Potential Loyalist",
        "Loyal Customers",
        "Promising",
        "New Customers",
        "Can't Lose Them",
        "At Risk",
        "Need Attention",
        "About To Sleep",
        "Lost",
    ],
    recency_lower=[5, 3, 2, 3, 4, 1, 1, 1, 2, 1],
    recency_upper=[5, 5, 4, 4, 5, 2, 2, 3, 3, 1],
    frequency_lower=[5, 3, 2, 1, 1, 3, 2, 3, 1, 1],
    frequency_upper=[5, 5, 4, 3, 3, 4, 5, 5, 3, 5],
    monetary_lower=[5, 2, 2, 3, 1, 4, 4, 3, 1, 1],
    monetary_upper=[5, 5, 4, 5, 5, 5, 5, 5, 4, 5],
)

print(rfm_segment_summary(segments).to_string(index=False))
```

```text { .output }
           segment  customers  orders   revenue    aov
    About To Sleep        131     144   5507.18  38.24
           At Risk         34     362  21150.47  58.43
   Can't Lose Them         32     168  10691.44  63.64
         Champions         72    1254  82599.64  65.87
              Lost        144     203   7331.45  36.12
   Loyal Customers        157     516  23220.46  45.00
    Need Attention         27     107   3594.93  33.60
     New Customers         77      98   4681.50  47.77
Potential Loyalist        320    2260 123046.02  54.45
         Promising          6       6    625.81 104.30
```
