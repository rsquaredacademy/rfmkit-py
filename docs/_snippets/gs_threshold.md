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
           1.0           29.0              1.0              1.0
          29.0          105.6              1.0              1.0
         105.6          258.0              1.0              3.0
         258.0          453.4              3.0              6.0
         453.4          731.0              6.0            107.0

 monetary_lower  monetary_upper
          7.580          37.486
         37.486          64.932
         64.932         125.250
        125.250         326.206
        326.206        9564.850
```
