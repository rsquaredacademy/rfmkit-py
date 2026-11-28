```python
from rfmkit import rfm_segment_summary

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

summary = rfm_segment_summary(segments)
print(
    summary.set_index("segment")
    .loc[
        [
            "Champions",
            "Loyal",
            "New / promising",
            "Needs attention",
            "At risk (high value)",
            "Lost / hibernating",
        ]
    ]
    .reset_index()
    .to_string(index=False)
)
```

```text { .output }
             segment  customers  orders   revenue   aov
           Champions        239    2666 162543.16 60.97
               Loyal        112     711  39762.22 55.92
     New / promising        116     190   7873.29 41.44
     Needs attention        133     247   9553.46 38.68
At risk (high value)        159     965  49681.35 51.48
  Lost / hibernating        241     339  13035.42 38.45
```
