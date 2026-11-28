#!/usr/bin/env python
"""Build the whole rfmkit Pages artifact exactly as CI does.

The published site has three language-scoped sections:

* ``/``    the static landing page (``landing/``), not built by MkDocs;
* ``/py/`` the MkDocs site (``mkdocs.yml``), with ``site_url`` under ``/py/``;
* ``/r/``  reserved for the R package documentation; nothing is built now.

Run from the repository root::

    python tools/build_site.py

The output is ``_site/``:

    _site/index.html                 landing page
    _site/404.html                   one branded 404 for the whole domain
    _site/robots.txt                 points at the root sitemap index
    _site/sitemap.xml                sitemap index (/py/ and the landing page)
    _site/sitemap-landing.xml        the landing page's own sitemap
    _site/CNAME                      rfmkit.rsquaredacademy.com
    _site/assets/                    vendored rsatemplate + brand assets
    _site/py/                        the MkDocs build
    _site/<old path>/index.html      redirect stubs for the pre-/py/ URLs

The old top-level URLs are generated from the MkDocs output, so a new page
automatically gets a redirect stub.  GitHub Pages has no server redirects, so
each stub is a meta refresh plus a canonical link and ``noindex``.
"""

from __future__ import annotations

import gzip
import html
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "_site"
PY_SITE = SITE / "py"

SITE_URL = "https://rfmkit.rsquaredacademy.com"
PY_URL = f"{SITE_URL}/py/"

LANDING_FILES = ("index.html", "404.html", "landing.css")


def version() -> str:
    """The package version, shown in the landing hero."""
    with (ROOT / "pyproject.toml").open("rb") as handle:
        return tomllib.load(handle)["project"]["version"]


def run_mkdocs() -> None:
    env = os.environ.copy()
    env["NO_MKDOCS_2_WARNING"] = "1"
    # Local runs may not have the package installed; CI installs ".[docs]".
    src = str(ROOT / "src")
    env["PYTHONPATH"] = os.pathsep.join(
        part for part in (src, env.get("PYTHONPATH", "")) if part
    )
    command = [
        sys.executable,
        "-m",
        "mkdocs",
        "build",
        "--strict",
        "--site-dir",
        str(PY_SITE),
    ]
    print("$", " ".join(command))
    subprocess.run(command, cwd=ROOT, env=env, check=True)


def copy_assets() -> None:
    """Expose the vendored rsatemplate and brand assets at the domain root."""
    shutil.copytree(ROOT / "docs" / "assets", SITE / "assets")
    shutil.copy2(
        ROOT / "docs" / "stylesheets" / "brand.css",
        SITE / "assets" / "brand.css",
    )


def copy_landing(package_version: str) -> None:
    for name in LANDING_FILES:
        source = ROOT / "landing" / name
        destination = SITE / name
        if name == "landing.css":
            destination = SITE / "assets" / name
        if name == "index.html":
            text = source.read_text(encoding="utf-8")
            text = text.replace("__RFMKIT_VERSION__", package_version)
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(text, encoding="utf-8", newline="\n")
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)


def place_cname() -> None:
    """Move the domain file from /py/ to the artifact root."""
    built = PY_SITE / "CNAME"
    if built.exists():
        shutil.move(str(built), str(SITE / "CNAME"))
        return
    source = ROOT / "docs" / "CNAME"
    if source.exists():
        shutil.copy2(source, SITE / "CNAME")


def remove_stale_files() -> None:
    # MkDocs writes a sitemap.xml.gz next to sitemap.xml; the hook replaces
    # sitemap.xml with /py/-scoped URLs, so the gzip copy would be stale.
    stale = PY_SITE / "sitemap.xml.gz"
    if stale.exists():
        stale.unlink()
    # The root sitemap index is the only sitemap advertised for robots.
    assert (PY_SITE / "sitemap.xml").exists(), "MkDocs did not write /py/sitemap.xml"


def write_root_files() -> None:
    (SITE / "robots.txt").write_text(
        "User-agent: *\n"
        "Allow: /\n"
        "\n"
        f"Sitemap: {SITE_URL}/sitemap.xml\n",
        encoding="utf-8",
        newline="\n",
    )

    (SITE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <sitemap>\n"
        f"    <loc>{PY_URL}sitemap.xml</loc>\n"
        "  </sitemap>\n"
        "  <sitemap>\n"
        f"    <loc>{SITE_URL}/sitemap-landing.xml</loc>\n"
        "  </sitemap>\n"
        "</sitemapindex>\n",
        encoding="utf-8",
        newline="\n",
    )

    (SITE / "sitemap-landing.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url>\n"
        f"    <loc>{SITE_URL}/</loc>\n"
        "  </url>\n"
        "</urlset>\n",
        encoding="utf-8",
        newline="\n",
    )


def write_redirect_stubs() -> list[str]:
    """Create a stub for every MkDocs page except the docs home page.

    ``/py/`` is already the docs home.  ``/`` belongs to the landing page, so
    it is not redirected anywhere.
    """
    written: list[str] = []
    for index in sorted(PY_SITE.rglob("index.html")):
        relative = index.parent.relative_to(PY_SITE).as_posix()
        if relative == ".":
            continue
        target = f"/py/{relative}/"
        destination = SITE / relative / "index.html"
        if destination.exists():
            raise SystemExit(f"redirect stub would overwrite {destination}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        escaped_target = html.escape(target, quote=True)
        destination.write_text(
            "<!DOCTYPE html>\n"
            '<html lang="en">\n'
            "<head>\n"
            '<meta charset="utf-8">\n'
            "<title>Moved &bull; rfmkit</title>\n"
            f'<link rel="canonical" href="{SITE_URL}{escaped_target}">\n'
            '<meta name="robots" content="noindex">\n'
            f'<meta http-equiv="refresh" content="0; url={escaped_target}">\n'
            f'<script>window.location.replace("{escaped_target}");</script>\n'
            "</head>\n"
            "<body>\n"
            f'<p>This page has moved to <a href="{escaped_target}">{escaped_target}</a>.</p>\n'
            "</body>\n"
            "</html>\n",
            encoding="utf-8",
            newline="\n",
        )
        written.append(target)
    return written


def write_sitemap_gzip() -> None:
    """Keep the conventional compressed sitemap in step with /py/sitemap.xml."""
    data = (PY_SITE / "sitemap.xml").read_bytes()
    with gzip.open(PY_SITE / "sitemap.xml.gz", "wb") as handle:
        handle.write(data)


def main() -> int:
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir(parents=True)

    run_mkdocs()
    copy_assets()
    copy_landing(version())
    place_cname()
    remove_stale_files()
    write_root_files()
    redirects = write_redirect_stubs()
    write_sitemap_gzip()

    print(f"built {SITE}")
    print(f"  redirect stubs: {len(redirects)}")
    for target in redirects:
        old = target.removeprefix("/py/")
        print(f"    /{old} -> {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
