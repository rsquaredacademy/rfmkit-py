"""rfmkit: recency, frequency and monetary analysis in pure pandas.

The public API keeps the R ``rfm`` 0.5.1 names so R and Python learners see
the same calls.
"""

from .datasets import load_customers, load_orders
from .plot import rfm_plot_segment_summary
from .segment import rfm_segment, rfm_segment_summary
from .table import RFMTable, rfm_table_customer, rfm_table_order

__version__ = "0.1.1"

__all__ = [
    "RFMTable",
    "load_customers",
    "load_orders",
    "rfm_plot_segment_summary",
    "rfm_segment",
    "rfm_segment_summary",
    "rfm_table_customer",
    "rfm_table_order",
]
