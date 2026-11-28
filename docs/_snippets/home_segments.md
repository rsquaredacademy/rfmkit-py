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
           segment  customers  orders   revenue   aov
    About To Sleep        177     183   6924.59 37.84
           At Risk         21     306  17927.99 58.59
   Can't Lose Them         30     116   8599.50 74.13
         Champions         90    2137 158266.50 74.06
              Lost        148     170   6830.55 40.18
   Loyal Customers         72     202   8787.36 43.50
    Need Attention         29      71   2599.09 36.61
     New Customers         84      85   3254.69 38.29
Potential Loyalist        320    1850 106279.84 57.45
         Promising         29      29   2770.84 95.55
```
