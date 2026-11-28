"""Shared fixture loading and the rfmkit adapter used by the parity tests."""

from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest

from rfmkit import (
    RFMTable,
    rfm_segment,
    rfm_segment_summary,
    rfm_table_customer,
    rfm_table_order,
)

FIXTURE_ROOT = Path(__file__).parent / "fixtures" / "rfmkit"
TOL = 1e-9
RFM_INTEGER_COLUMNS = (
    "transaction_count",
    "recency_score",
    "frequency_score",
    "monetary_score",
)
SUMMARY_INTEGER_COLUMNS = ("customers", "orders")
SUMMARY_FLOAT_COLUMNS = ("revenue", "aov")


def load_manifest() -> dict[str, Any]:
    with (FIXTURE_ROOT / "manifest.json").open(encoding="utf-8") as handle:
        return json.load(handle)


def load_case(case: dict[str, Any]) -> dict[str, Any]:
    path = case.get("file") or f"cases/{case['case_id']}.json"
    with (FIXTURE_ROOT / path).open(encoding="utf-8") as handle:
        return json.load(handle)


def load_cases() -> list[dict[str, Any]]:
    return [load_case(case) for case in load_manifest()["cases"]]


def _read_csv(relative: str) -> pd.DataFrame:
    path = FIXTURE_ROOT / relative
    return pd.read_csv(
        path,
        dtype={"customer_id": str, "segment": str},
        keep_default_na=True,
    )


def _input_frame(case: dict[str, Any]) -> pd.DataFrame:
    path = case["path"]
    params = case["params"]
    if "input_file" in case:
        data = _read_csv(case["input_file"])
        if path == "order":
            data["order_date"] = pd.to_datetime(data["order_date"])
        else:
            data["n_transactions"] = data["n_transactions"].astype(float)
            data["total_revenue"] = data["revenue"].astype(float)
            if params["recency_kind"] == "days":
                data["recency"] = data["recency_days"].astype(float)
            else:
                data["recency"] = pd.to_datetime(data["most_recent_visit"])
        return data

    rows = case["inputs"]["customers"]
    data = pd.DataFrame(rows)
    if path == "order":
        if data.empty and len(data.columns) == 0:
            # Q13: the fixture records a zero-row order table as [].
            data = pd.DataFrame(
                {
                    "customer_id": pd.Series(dtype=object),
                    "order_date": pd.Series(dtype="datetime64[ns]"),
                    "revenue": pd.Series(dtype="float64"),
                }
            )
        else:
            data["order_date"] = pd.to_datetime(data["order_date"])
            if case["case_id"] == "edge_posixct_date":
                # Q6: the fixture source is POSIXct; JSON only keeps the date,
                # so restore the time-of-day component the case is about.
                data["order_date"] = data["order_date"] + pd.Timedelta(hours=10)
    else:
        if params["recency_kind"] == "date":
            data["recency"] = pd.to_datetime(data["recency"])
        else:
            data["recency"] = data["recency"].astype(float)
    return data


def run_rfmkit(case: dict[str, Any]) -> RFMTable | pd.DataFrame:
    """Map one fixture case to the public rfmkit API."""
    if case["kind"] == "summary":
        return rfm_segment_summary(pd.DataFrame(case["inputs"]["rows"]))

    params = case["params"]
    data = _input_frame(case)
    analysis_date = pd.Timestamp(params["analysis_date"])
    common = dict(
        recency_bins=params["recency_bins"],
        frequency_bins=params["frequency_bins"],
        monetary_bins=params["monetary_bins"],
    )

    if case["path"] == "order":
        table: RFMTable = rfm_table_order(
            data,
            "customer_id",
            "order_date",
            "revenue",
            analysis_date,
            **common,
        )
    else:
        table = rfm_table_customer(
            data,
            "customer_id",
            "n_transactions",
            "recency",
            "total_revenue",
            analysis_date,
            **common,
        )

    spec = params.get("segment_spec")
    if spec:
        segmented = rfm_segment(table, **spec)
        segmented.attrs["_rfmkit_threshold"] = table.threshold
        result: RFMTable | pd.DataFrame = segmented
    else:
        result = table
    assert_rfm_dtypes(result)
    return result


def assert_rfm_dtypes(result: RFMTable | pd.DataFrame) -> None:
    """Scores and counts must come out as integers, ``rfm_score`` as float."""
    frame = result_frame(result)
    for column in RFM_INTEGER_COLUMNS:
        assert pd.api.types.is_integer_dtype(frame[column].dtype), (
            f"{column} must have an integer dtype, got {frame[column].dtype}"
        )
    assert pd.api.types.is_float_dtype(frame["rfm_score"].dtype), (
        f"rfm_score must have a float dtype, got {frame['rfm_score'].dtype}"
    )


def result_frame(result: RFMTable | pd.DataFrame) -> pd.DataFrame:
    return result.rfm if isinstance(result, RFMTable) else result


def result_threshold(result: RFMTable | pd.DataFrame) -> pd.DataFrame:
    if isinstance(result, RFMTable):
        return result.threshold
    return result.attrs["_rfmkit_threshold"]


def expected_rows(case: dict[str, Any]) -> list[dict[str, Any]]:
    if case["kind"] == "csv":
        return _read_csv(case["expected"]["rfm_file"]).to_dict("records")
    return case["expected"]["rfm"]


def expected_threshold(case: dict[str, Any]) -> list[dict[str, Any]]:
    if case["kind"] == "csv":
        return _read_csv(case["expected"]["threshold_file"]).to_dict("records")
    return case["expected"]["threshold"]


def frame_records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for row in frame.to_dict("records"):
        clean: dict[str, Any] = {}
        for key, value in row.items():
            if isinstance(value, (np.integer,)):
                clean[key] = int(value)
            elif isinstance(value, (np.floating,)):
                clean[key] = float(value)
            elif value is pd.NA or value is None:
                clean[key] = None
            elif isinstance(value, float) and np.isnan(value):
                clean[key] = None
            else:
                clean[key] = value
        records.append(clean)
    return records


def close_or_null(got: Any, expected: Any) -> None:
    expected_null = expected is None or (
        isinstance(expected, float) and np.isnan(expected)
    )
    if expected_null:
        assert got is None or (
            isinstance(got, float) and np.isnan(got)
        ), f"expected null, got {got!r}"
    else:
        assert got is not None, f"expected {expected!r}, got null"
        assert float(got) == pytest.approx(float(expected), abs=TOL)


def assert_score(got: Any, expected: Any, column: str) -> None:
    if expected is None:
        assert got is None, f"{column}: expected null, got {got!r}"
    else:
        assert got is not None, f"{column}: expected {expected!r}, got null"
        assert int(got) == int(expected), f"{column}: {got!r} != {expected!r}"


def dataset_md5(relative: str) -> str:
    """MD5 of the uncompressed file, as recorded in the manifest."""
    with gzip.open(FIXTURE_ROOT / relative, "rb") as handle:
        return hashlib.md5(handle.read()).hexdigest()
