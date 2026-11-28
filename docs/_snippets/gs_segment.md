```python
from rfmkit import rfm_segment

segments = rfm_segment(
    table,
    segment_names=[
        "Champions",
        "Loyal customers",
        "Potential loyalists",
        "At risk",
        "Hibernating",
    ],
    recency_lower=[4, 3, 3, 1, 1],
    recency_upper=[5, 5, 5, 2, 2],
    frequency_lower=[4, 3, 1, 3, 1],
    frequency_upper=[5, 5, 3, 5, 2],
    monetary_lower=[4, 3, 1, 3, 1],
    monetary_upper=[5, 5, 3, 5, 2],
)

print(segments["segment"].value_counts().to_string())
```

```text { .output }
segment
Potential loyalists    223
Loyal customers        220
Hibernating            188
At risk                167
Champions              154
Others                  48
```
