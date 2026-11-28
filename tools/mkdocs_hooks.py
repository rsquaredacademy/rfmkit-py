"""MkDocs hooks for the rfmkit documentation site.

Two small jobs that MkDocs/plugins do not do out of the box:

* expose the installed package version to the theme (the header badge and the
  home-page install card), and
* write a sitemap.xml after the build, built from the generated directory
  pages and the configured ``site_url``.

The sitemap is deliberately generated rather than committed so it always
matches the navigation and the deployed URL.
"""

from __future__ import annotations

import importlib.metadata
import tomllib
from pathlib import Path
from xml.sax.saxutils import escape


def _package_version() -> str | None:
    try:
        return importlib.metadata.version("rfmkit")
    except importlib.metadata.PackageNotFoundError:
        pass
    pyproject = Path("pyproject.toml")
    if pyproject.exists():
        with pyproject.open("rb") as handle:
            return tomllib.load(handle).get("project", {}).get("version")
    return None


def _add_course_nav(config) -> None:
    """Add the Learn RFM section from extra.courses.

    The course URLs live only in mkdocs.yml's ``extra.courses`` so switching
    them later is a one-line change; building the nav entry here keeps the
    mobile drawer in step with the navbar and the home card.
    """
    courses = config.extra.get("courses") or {}
    if not config.nav or not courses:
        return
    if any(isinstance(item, dict) and "Learn RFM" in item for item in config.nav):
        return
    entries = []
    for key in ("rfm", "python"):
        course = courses.get(key)
        if course and course.get("url"):
            entries.append(
                {
                    course["label"]: (
                        course["url"]
                        + "?utm_source=docs&utm_medium=navbar&utm_campaign=rfmkit"
                    )
                }
            )
    if entries:
        config.nav.append({"Learn RFM": entries})


def on_config(config):
    version = _package_version()
    if version:
        config.extra["package_version"] = version
    _add_course_nav(config)
    return config


def on_post_build(config):
    site_url = (config.site_url or "").rstrip("/")
    if not site_url:
        return
    site_dir = Path(config.site_dir)
    entries: list[tuple[str, Path]] = []

    for index in sorted(site_dir.rglob("index.html")):
        relative = index.relative_to(site_dir).parent.as_posix()
        url = site_url + "/" if relative == "." else f"{site_url}/{relative}/"
        entries.append((url, index))

    if not entries:
        return

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for url, _ in entries:
        lines.append("  <url>")
        lines.append(f"    <loc>{escape(url)}</loc>")
        lines.append("  </url>")
    lines.append("</urlset>")
    lines.append("")

    (site_dir / "sitemap.xml").write_text("\n".join(lines), encoding="utf-8")
