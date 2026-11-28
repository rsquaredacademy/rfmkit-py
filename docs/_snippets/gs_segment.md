```python
from rfmkit import rfm_segment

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

print(segments["segment"].value_counts().to_string())
```

```text { .output }
segment
Potential Loyalist    201
About To Sleep        176
Lost                  149
New Customers         145
Champions             109
Promising              83
Can't Lose Them        61
Loyal Customers        36
Need Attention         26
Others                  8
At Risk                 6
```
