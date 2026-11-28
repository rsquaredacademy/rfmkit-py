"""Packaging and release-workflow checks (audit L5)."""

from __future__ import annotations

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_py_typed_marker_exists():
    assert (ROOT / "src" / "rfmkit" / "py.typed").is_file()


def test_license_metadata_uses_pep639_spdx_expression():
    with (ROOT / "pyproject.toml").open("rb") as handle:
        project = tomllib.load(handle)["project"]
    assert project["license"] == "MIT"
    assert project["license-files"] == ["LICENSE"]
    assert not any(
        classifier.startswith("License ::")
        for classifier in project.get("classifiers", [])
    ), "the deprecated License :: classifier must be gone"


def test_release_tests_before_publishing():
    workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(
        encoding="utf-8"
    )
    assert "\n  test:\n" in workflow
    assert "needs: test" in workflow
    assert "pytest" in workflow
    pypi = workflow.split("\n  pypi:\n", 1)[1]
    assert "needs: test" in pypi
