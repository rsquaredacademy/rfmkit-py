```python
from rfmkit import rfm_segment_summary

summary = rfm_segment_summary(segments)
print(summary.to_string(index=False))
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
