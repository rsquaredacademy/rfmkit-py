```python
from rfmkit import rfm_segment_summary

classic_summary = rfm_segment_summary(segments)
print(classic_summary.to_string(index=False))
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
