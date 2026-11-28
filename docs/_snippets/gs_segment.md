```python
import numpy as np

segments = table.rfm.copy()
segments["fm"] = np.round(
    (segments["frequency_score"] + segments["monetary_score"]) / 2
).astype(int)

r, fm = segments["recency_score"], segments["fm"]
segments["segment"] = np.select(
    [
        (r >= 4) & (fm >= 4),  # Champions
        ((r == 3) & (fm >= 4)) | ((r >= 4) & (fm == 3)),  # Loyal
        (r >= 4) & (fm <= 2),  # New / promising
        (r == 3) & (fm <= 3),  # Needs attention
        (r <= 2) & (fm >= 3),  # At risk (high value)
        (r <= 2) & (fm <= 2),  # Lost / hibernating
    ],
    [
        "Champions",
        "Loyal",
        "New / promising",
        "Needs attention",
        "At risk (high value)",
        "Lost / hibernating",
    ],
    default="",
)
assert (segments["segment"] != "").all()

print(segments["segment"].value_counts().to_string())
```

```text { .output }
segment
Lost / hibernating      241
Champions               239
At risk (high value)    159
Needs attention         133
New / promising         116
Loyal                   112
```
