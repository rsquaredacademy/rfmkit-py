```python
from rfmkit import rfm_segment_summary

summary = rfm_segment_summary(segments)
print(summary.to_string(index=False))
```

```text { .output }
            segment  customers  orders  revenue   aov
            At risk        167    1157 50843.38 43.94
          Champions        154    1404 61519.41 43.82
        Hibernating        188     371 14139.84 38.11
    Loyal customers        220    1343 58753.34 43.75
             Others         48     158  7985.02 50.54
Potential loyalists        223     567 21902.44 38.63
```
