#!/usr/bin/env python
"""Build the whole rfmkit Pages artifact exactly as CI does.

The published site has three language-scoped sections:

* ``/``    the two-language landing page (``landing/``), not built by MkDocs;
* ``/py/`` the MkDocs site (``mkdocs.yml``), with ``site_url`` under ``/py/``;
* ``/r/``  the published rfm pkgdown site, copied from rfm at ``RFM_DOCS_REF``.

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
    _site/r/                         the rfm pkgdown docs (RFM_DOCS_REF)
    _site/site-kit/                  root copy for rfm's absolute /site-kit/ links
    _site/<old path>/index.html      redirect stubs for the pre-/py/ URLs

``/r/`` is deliberately not in the root sitemap index: its canonical home is
https://rfm.rsquaredacademy.com, not this domain.

The old top-level URLs are generated from the MkDocs output, so a new page
automatically gets a redirect stub.  GitHub Pages has no server redirects, so
each stub is a meta refresh plus a canonical link and ``noindex``.
"""

from __future__ import annotations

import gzip
import html
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "_site"
PY_SITE = SITE / "py"
R_SITE = SITE / "r"

sys.path.insert(0, str(ROOT / "tools"))
import build_landing  # noqa: E402  (needs ROOT on sys.path first)

SITE_URL = "https://rfmkit.rsquaredacademy.com"
PY_URL = f"{SITE_URL}/py/"

# The R docs are the rfm pkgdown site exactly as published at
# https://rfm.rsquaredacademy.com.  Netlify builds that site from the rfm
# package's develop branch docs/ folder.  Change this one ref (and, if the
# package changes, RFM_REPO_URL/RFM_REPO_DIR) to move /r/ to another R
# package.  docs-site/README.md records the switch.
RFM_REPO_URL = "https://github.com/rsquaredacademy/rfm"
# d1b036f on develop (the live rfm.rsquaredacademy.com state).  The full SHA
# is used because actions/checkout fetches the ref directly.
RFM_DOCS_REF = "d1b036f43e31774fd087d22c6e93a0204c7aa629"
RFM_DOCS_URL = "https://rfm.rsquaredacademy.com"
RFM_REPO_DIR_ENV = "RFM_REPO_DIR"
# Netlify-only files and rfm's own robots/sitemap stay out of /r/.
RFM_EXCLUDE = (
    "_headers",
    "_redirects",
    "CNAME",
    "netlify.toml",
    "robots.txt",
    "sitemap.xml",
    "sitemap.xml.gz",
)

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


def _rfm_repo_dir() -> Path:
    """The local rfm checkout: CI sets RFM_REPO_DIR, local runs use the clone."""
    declared = os.environ.get(RFM_REPO_DIR_ENV)
    candidates = [Path(declared)] if declared else []
    candidates.extend(
        (
            ROOT.parents[1] / "marketing" / "rfm",
            Path("F:/R/Packages/marketing/rfm"),
        )
    )
    for candidate in candidates:
        candidate = candidate.expanduser().resolve()
        if (candidate / ".git").exists():
            return candidate
    raise SystemExit(
        "rfm checkout not found; set "
        f"{RFM_REPO_DIR_ENV} to a clone of {RFM_REPO_URL}"
    )


def _canonical_path(relative: Path) -> str:
    """The rfm.rsquaredacademy.com path matching a file under _site/r/."""
    posix = relative.as_posix()
    if posix == "index.html":
        return "/"
    if posix.endswith("/index.html"):
        return "/" + posix[: -len("index.html")]
    return "/" + posix


def _fix_canonicals() -> tuple[int, int, int]:
    """Make every /r/ HTML page carry one canonical to its rfm twin.

    Returns (pages, already correct, added or fixed).
    """
    tag_re = re.compile(
        r"<link\b[^>]*\brel=[\"']canonical[\"'][^>]*>", re.IGNORECASE
    )
    href_re = re.compile(r"\bhref=[\"']([^\"']*)[\"']", re.IGNORECASE)
    pages = correct = changed = 0
    for page in sorted(R_SITE.rglob("*.html")):
        relative = page.relative_to(R_SITE)
        expected = RFM_DOCS_URL + _canonical_path(relative)
        text = page.read_text(encoding="utf-8", errors="replace")
        # pkgdown writes a couple of non-page HTML files (site verification
        # tokens).  They have no <head> and are not documents.
        if not re.search(r"<head\b", text, re.IGNORECASE):
            continue
        pages += 1
        tags = tag_re.findall(text)
        # rfm's own tags are authoritative.  pkgdown deliberately points a
        # few aliases and index pages at the live site's own path, which is
        # not always the file path; keep those and only add or repair a tag
        # that is missing or points away from rfm.rsquaredacademy.com.
        good = False
        if tags:
            hrefs = href_re.findall(tags[0])
            good = bool(hrefs) and hrefs[0].startswith(RFM_DOCS_URL + "/")
        if good and len(tags) == 1:
            correct += 1
            continue

        replacement = f'<link rel="canonical" href="{expected}">'
        if tags and good:
            # Keep the first (valid rfm) tag and drop only duplicates.
            for duplicate in tags[1:]:
                text = text.replace(duplicate, "", 1)
        elif tags:
            # The first tag points somewhere else: correct it.
            text = text.replace(tags[0], replacement, 1)
            for duplicate in tags[1:]:
                text = text.replace(duplicate, "", 1)
        else:
            head_end = re.search(r"</head\s*>", text, re.IGNORECASE)
            if not head_end:
                raise SystemExit(f"cannot add canonical (no </head>): {page}")
            text = (
                text[: head_end.start()]
                + replacement
                + "\n"
                + text[head_end.start() :]
            )
        page.write_text(text, encoding="utf-8", newline="\n")
        changed += 1
    return pages, correct, changed


def _repair_escaping_links() -> int:
    """Keep /r/'s relative links inside /r/.

    A pkgdown page at the docs root can contain ``../CONDUCT.html`` (rfm's
    CONTRIBUTING page does).  At rfm.rsquaredacademy.com that normalises back
    to the domain root, but under /r/ it would leave the section and 404.
    Drop only the extra leading ``../`` segments; everything else is kept.
    """
    link_re = re.compile(
        r"((?:href|src)\s*=\s*[\"'])((?:\.\./)+)([^\"']*)([\"'])",
        re.IGNORECASE,
    )
    repaired = 0
    for page in sorted(R_SITE.rglob("*.html")):
        depth = len(page.relative_to(R_SITE).parent.parts)
        text = page.read_text(encoding="utf-8", errors="replace")

        def fix(match: re.Match[str]) -> str:
            nonlocal repaired
            prefix, ups, rest, quote = match.groups()
            count = ups.count("../")
            if count <= depth:
                return match.group(0)
            repaired += 1
            return f"{prefix}{'../' * depth}{rest}{quote}"

        updated = link_re.sub(fix, text)
        if updated != text:
            page.write_text(updated, encoding="utf-8", newline="\n")
    return repaired


def copy_rfm_docs() -> None:
    """Copy the pinned rfm docs/ tree to _site/r/ and repair its canonicals.

    The rfm clone is read-only: ``git archive`` extracts the recorded ref into
    a temporary directory.  In CI the workflow checks out rfm at
    ``RFM_DOCS_REF`` and sets ``RFM_REPO_DIR``; locally the same function reads
    ``F:/R/Packages/marketing/rfm``.
    """
    repository = _rfm_repo_dir()
    command = [
        "git",
        "-C",
        str(repository),
        "archive",
        "--format=tar",
        RFM_DOCS_REF,
        "docs",
    ]
    print("$", " ".join(command))
    result = subprocess.run(command, capture_output=True, check=False)
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", "replace").strip()
        raise SystemExit(f"git archive failed: {message}")

    with tempfile.TemporaryDirectory(prefix="rfm-docs-") as temporary:
        with tarfile.open(fileobj=io.BytesIO(result.stdout), mode="r:") as archive:
            try:
                archive.extractall(temporary, filter="data")
            except TypeError:  # Python < 3.11.4 has no extraction filter
                archive.extractall(temporary)
        source = Path(temporary) / "docs"
        if not source.is_dir():
            raise SystemExit(f"{RFM_DOCS_REF} has no docs/ folder in {repository}")
        shutil.copytree(
            source,
            R_SITE,
            ignore=shutil.ignore_patterns(*RFM_EXCLUDE),
        )

    # rfm's header links /site-kit/* at the domain root (its Netlify deploy
    # copies it there).  Serve the same vendored kit so /r/ pages keep their
    # consent and sign-up behaviour.
    shutil.copytree(
        SITE / "assets" / "rsatemplate" / "site-kit",
        SITE / "site-kit",
    )

    repaired = _repair_escaping_links()
    pages, correct, changed = _fix_canonicals()
    print(
        f"  /r/: {pages} HTML pages, {correct} canonicals already correct, "
        f"{changed} added or fixed; {repaired} escaping relative links repaired"
    )


def copy_landing(package_version: str) -> None:
    # The "What it does" flow is scored from the bundled data on every build,
    # so the landing page cannot drift from a fresh rfmkit run.
    flow = build_landing.build_flow(SITE / "assets")
    assets = ROOT / "landing" / "assets"
    if assets.is_dir():
        shutil.copytree(assets, SITE / "assets", dirs_exist_ok=True)
    for name in LANDING_FILES:
        source = ROOT / "landing" / name
        destination = SITE / name
        if name == "landing.css":
            destination = SITE / "assets" / name
        if name == "index.html":
            text = source.read_text(encoding="utf-8")
            text = text.replace("__RFMKIT_VERSION__", package_version)
            text = text.replace("__RFMKIT_FLOW__", flow["html"])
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
    copy_rfm_docs()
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
