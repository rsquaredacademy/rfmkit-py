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
           1.0           22.0              1.0              1.0
          22.0           71.6              1.0              2.0
          71.6          229.4              2.0              4.0
         229.4          423.2              4.0              7.0
         423.2          723.0              7.0             42.0

 monetary_lower  monetary_upper
         12.150          45.956
         45.956          91.024
         91.024         190.832
        190.832         393.448
        393.448        3535.200
```
