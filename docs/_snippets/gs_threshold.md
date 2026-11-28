```python
print(
    table.threshold[
        ["recency_lower", "recency_upper", "frequency_lower", "frequency_upper"]
    ].to_string(index=False)
)
print()
print(table.threshold[["monetary_lower", "monetary_upper"]].to_string(index=False))
```

```text { .output }
 recency_lower  recency_upper  frequency_lower  frequency_upper
           1.0           25.8              1.0              1.0
          25.8          155.6              1.0              1.0
         155.6          302.4              1.0              3.0
         302.4          438.0              3.0              9.0
         438.0          717.0              9.0             76.0

 monetary_lower  monetary_upper
          2.780          20.938
         20.938          26.548
         26.548          79.824
         79.824         504.928
        504.928       20499.060
```
