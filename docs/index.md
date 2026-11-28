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

The first three customers have RFM scores 234, 322 and 213; the component
scores run recency, frequency and monetary, then `rfm_score` combines them.

Label the top customers with `rfm_segment()` and summarise them with
`rfm_segment_summary()`.

--8<-- "_snippets/home_segments.md"

The Champions rule claims 38 customers and 480 orders, and the other 962
customers fall into `Others`.

## Next steps

- [Get started](get-started.md) walks through the bundled data and every
  function with real output.
- [Reference](reference/index.md) documents each function and `RFMTable`.
- [Differences from R](differences-from-r.md) lists the deliberate departures
  from R `rfm` 0.5.1.
