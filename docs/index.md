---
hide:
  - toc
---

# rfmkit

## Overview

rfmkit scores customers by recency, frequency and monetary value and turns
those scores into segments, for marketing analysts and R learners who want the
same numbers as the R [`rfm`](https://rfm.rsquaredacademy.com) package in pure
pandas and matplotlib (no compiled code, so it also runs in Pyodide).

## Install

Install the package with pip.

```bash
pip install rfmkit
```

rfmkit needs Python 3.11+ with pandas 2.2+, numpy and matplotlib.

## Quick example

Score the bundled orders with `rfm_table_order()`.

--8<-- "_snippets/home_table.md"

The first three customers have RFM scores 555, 255 and 345; the component
scores run recency, frequency and monetary, then `rfm_score` combines them.
`recency_days` is a whole-day integer column.

Label the top customers with `rfm_segment()` and summarise them with
`rfm_segment_summary()`.

--8<-- "_snippets/home_segments.md"

The ten standard R `rfm` segments claim 992 customers. Champions alone has
109 customers generating 1,408,933.80 from 5,537 orders, while the 8 customers
left in `Others` have the lowest average order value, 4.25. The [segment
table](get-started.md#assign-segment-labels) is defined once on Get started.

## Next steps

- [Get started](get-started.md) walks through the bundled data and every
  function with real output.
- [Reference](reference/index.md) documents each function and `RFMTable`.
- [Differences from R](differences-from-r.md) lists the deliberate departures
  from R `rfm` 0.5.1.
