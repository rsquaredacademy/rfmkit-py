```python
from rfmkit import rfm_plot_segment_summary

ax = rfm_plot_segment_summary(
    summary,
    metric="customers",
    sort=True,
)
print(type(ax).__name__)
ax.figure.savefig(
    "docs/assets/images/segment-summary.png",
    dpi=160,
    bbox_inches="tight",
    metadata={"Software": "rfmkit docs"},
)
```

```text { .output }
Axes
```

![Customers by segment](assets/images/segment-summary.png)
