#!/usr/bin/env python
"""Vendor the rsatemplate pkgdown assets into the MkDocs site.

rsatemplate is the Rsquared Academy pkgdown template ("Direction B").  rfmkit
uses the same design in MkDocs Material by copying the template's CSS, JS,
site-kit and 404 source files unchanged, then applying a small MkDocs-specific
layer in ``docs/stylesheets/rsalook.css``.

Usage (from the repository root)::

    python tools/sync_rsatemplate.py --source ../rsatemplate
    python tools/sync_rsatemplate.py --source ../rsatemplate --commit 9c01722
    python tools/sync_rsatemplate.py --source ../rsatemplate --check

``--source`` may also come from the ``RSATEMPLATE_DIR`` environment variable.
The commit is resolved with ``git rev-parse`` and each file is read with
``git show <commit>:<path>``, so the working tree of the source checkout does
not need to be at that commit.  The source repository and commit are written to
``docs/assets/rsatemplate/SOURCE``.

A plain ``--check`` validates the vendored files against the commit recorded in
``SOURCE`` (not the source checkout's current HEAD), so it still passes when the
checkout has moved on.  Pass ``--commit HEAD`` explicitly to ask whether the
vendored files match the source checkout's current commit.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

REPO_URL = "https://github.com/rsquaredacademy/rsatemplate"
ASSET_ROOT = Path("inst/pkgdown/assets")

# Files copied unchanged from rsatemplate.  Keep this list in sync with the
# vendored tree; the SOURCE file records the exact commit.
FILES = (
    "css/tokens.css",
    "css/rsatemplate.css",
    "js/rsatemplate.js",
    "js/theme-init.js",
    "site-kit/rsa-analytics.js",
    "site-kit/rsa-consent.css",
    "site-kit/rsa-signup.js",
    "site-kit/rsa-signup.css",
    "site-kit/VERSION",
    "404.html",
    "robots.txt",
)

DEST_ROOT = Path("docs/assets/rsatemplate")


def run_git(source: Path, *args: str) -> bytes:
    result = subprocess.run(
        ["git", "-C", str(source), *args],
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", "replace").strip()
        raise SystemExit(f"git {' '.join(args)} failed: {message}")
    return result.stdout


def read_file(source: Path, commit: str, path: str) -> bytes:
    repository_path = f"{ASSET_ROOT.as_posix()}/{path}"
    return run_git(source, "show", f"{commit}:{repository_path}")


def _recorded_commit() -> str | None:
    """The commit recorded in the vendored SOURCE file, if there is one."""
    source_path = DEST_ROOT / "SOURCE"
    if not source_path.exists():
        return None
    for line in source_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("commit:"):
            return line.split(":", 1)[1].strip()
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        default=os.environ.get("RSATEMPLATE_DIR"),
        help="path to the rsatemplate git checkout (or set RSATEMPLATE_DIR)",
    )
    parser.add_argument(
        "--commit",
        default=None,
        help=(
            "rsatemplate revision to vendor (default: HEAD; with --check, the "
            "commit recorded in SOURCE)"
        ),
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="report whether the vendored files and SOURCE are current; write nothing",
    )
    args = parser.parse_args()

    if not args.source:
        parser.error("--source is required (or set RSATEMPLATE_DIR)")

    source = Path(args.source).expanduser().resolve()
    if not (source / ".git").exists():
        parser.error(f"{source} is not a git checkout")

    revision = args.commit
    if revision is None:
        if args.check:
            revision = _recorded_commit()
            if revision is None:
                parser.error("--check needs SOURCE or an explicit --commit")
        else:
            revision = "HEAD"

    commit = run_git(source, "rev-parse", revision).decode().strip()
    short = run_git(source, "rev-parse", "--short", revision).decode().strip()

    stale: list[str] = []
    written: list[str] = []

    for relative in FILES:
        expected = read_file(source, commit, relative)
        destination = DEST_ROOT / relative
        if args.check:
            actual = destination.read_bytes() if destination.exists() else None
            if actual != expected:
                stale.append(relative)
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(expected)
        written.append(relative)

    source_text = (
        f"repo: {REPO_URL}\n"
        f"commit: {commit}\n"
        f"commit_short: {short}\n"
        f"path: {ASSET_ROOT.as_posix()}\n"
        f"synced: {date.today().isoformat()}\n"
    )
    source_path = DEST_ROOT / "SOURCE"

    if args.check:
        actual_source = source_path.read_text(encoding="utf-8") if source_path.exists() else ""

        def without_sync_date(text: str) -> str:
            return "\n".join(
                line for line in text.splitlines() if not line.startswith("synced:")
            )

        if without_sync_date(actual_source) != without_sync_date(source_text):
            stale.append("SOURCE")
        if stale:
            print("rsatemplate assets are stale:")
            for relative in stale:
                print(f"  {relative}")
            print(
                "\nRun: python tools/sync_rsatemplate.py "
                f"--source {source} --commit {short}"
            )
            return 1
        print(f"rsatemplate assets match {short} ({commit}).")
        return 0

    source_path.write_text(source_text, encoding="utf-8")
    print(f"Synced {len(written)} files from {REPO_URL} at {short} ({commit}).")
    for relative in written:
        print(f"  {DEST_ROOT / relative}")
    print(f"  {source_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
