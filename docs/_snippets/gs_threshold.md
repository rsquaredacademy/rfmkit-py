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
           4.0          116.0              1.0              2.0
         116.0          184.0              2.0              3.0
         184.0          252.0              3.0              5.0
         252.0          349.2              5.0              7.0
         349.2          673.0              7.0             31.0

 monetary_lower  monetary_upper
         11.070          82.820
         82.820         144.532
        144.532         205.932
        205.932         314.258
        314.258        1470.760
```
