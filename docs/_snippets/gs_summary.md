```python
from rfmkit import rfm_segment_summary

summary = rfm_segment_summary(segments)
print(summary.to_string(index=False))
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
