```python
from rfmkit import rfm_segment, rfm_segment_summary

segments = rfm_segment(
    table,
    segment_names=["Champions"],
    recency_lower=[5], recency_upper=[5],
    frequency_lower=[5], frequency_upper=[5],
    monetary_lower=[5], monetary_upper=[5],
)
print(rfm_segment_summary(segments).to_string(index=False))
```

```text { .output }
  segment  customers  orders   revenue   aov
Champions         38     480  20842.98 43.42
   Others        962    4520 194300.45 42.99
```
