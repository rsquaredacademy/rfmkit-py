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
           segment  customers  orders    revenue    aov
    About To Sleep        176     178    4826.00  27.11
           At Risk          6      87    3427.31  39.39
   Can't Lose Them         61     308   29551.69  95.95
         Champions        109    5537 1408933.80 254.46
              Lost        149     157    4387.38  27.95
   Loyal Customers         36     150   10022.43  66.82
    Need Attention         26     303    1368.22   4.52
     New Customers        145     154    3044.56  19.77
            Others          8      34     144.63   4.25
Potential Loyalist        201    1625   76601.14  47.14
         Promising         83      83    4981.44  60.02
```
