# rfmkit website layout

The published site is one GitHub Pages artifact served at
<https://rfmkit.rsquaredacademy.com/> from the `docs` workflow
(`.github/workflows/docs.yml`). It has three language-scoped sections:

| Path  | What it is | Built from |
| ----- | ---------- | ---------- |
| `/`   | Two-language landing page: what rfmkit does, one card each for Python and R | `landing/` (plain static HTML) |
| `/py/`| The Python package documentation (MkDocs Material + rfmkit theme) | `mkdocs.yml`, `docs/` |
| `/r/` | The published R `rfm` documentation, exactly as at <https://rfm.rsquaredacademy.com> | `rsquaredacademy/rfm` at `RFM_DOCS_REF` |

`/` and `/py/` are built by MkDocs and `tools/build_site.py`; `mkdocs.yml` alone
still builds only the Python docs (`mkdocs build --strict`). `/r/` is copied
from the R package repository by `tools/build_site.py`; no R-generated HTML is
committed to this repository.

## Build and preview

```bash
python tools/build_site.py
python -m http.server 4197 --directory _site
```

Then open <http://127.0.0.1:4197/>. `_site/`, `.langs-tmp/` and `.r-src/` are
ignored by git.

`tools/build_site.py` does, in order:

1. runs `mkdocs build --strict --site-dir _site/py` (the `site_url` is
   `https://rfmkit.rsquaredacademy.com/py/`, so canonical links and the MkDocs
   sitemap are `/py/`-scoped);
2. scores the bundled Lumaquill Online orders with rfmkit
   (`tools/build_landing.py`) and writes the landing page's "What it does"
   flow and revenue-share charts into `_site/assets/`; then copies
   `landing/index.html`, `landing/404.html` and `landing/landing.css` into
   `_site/`, and copies the vendored `docs/assets/` tree, `landing/assets/`
   (the rfm hex sticker) and `docs/stylesheets/brand.css` to `_site/assets/`;
3. extracts `docs/` from the pinned `rfm` ref with `git archive` and copies it
   to `_site/r/` (see below), then copies the vendored site-kit to
   `_site/site-kit/` for rfm's absolute `/site-kit/` links;
4. moves `docs/CNAME` to the artifact root;
5. writes `robots.txt`, the root sitemap index (`sitemap.xml`) and the landing
   sitemap (`sitemap-landing.xml`);
6. generates a redirect stub at each old top-level URL from the MkDocs output
   (`get-started/`, `reference/…`, `differences-from-r/`, `changelog/`). The
   docs home page is skipped because `/` is the landing page; `/py/` needs no
   stub. A new docs page automatically gets a stub on the next build.

The old URLs are static stubs rather than HTTP redirects because GitHub Pages
does not support server-side redirects. Each stub has a meta refresh, the
canonical `/py/` URL and `noindex`.

## The R documentation at `/r/`

`/r/` is the R `rfm` pkgdown site as published at
<https://rfm.rsquaredacademy.com>. Netlify builds that site from the `docs/`
folder of the rfm package's **develop branch**; the pinned live state is rfm
commit **d1b036f**, generated with pkgdown 2.2.1 and the default Bootstrap 5
template (not rsatemplate). It has its own pkgdown footer, so the rsatemplate
footer is deliberately not applied there.

`tools/build_site.py` is the only place that knows the source:

```python
RFM_REPO_URL = "https://github.com/rsquaredacademy/rfm"
RFM_DOCS_REF = "d1b036f43e31774fd087d22c6e93a0204c7aa629"  # d1b036f
RFM_DOCS_URL = "https://rfm.rsquaredacademy.com"
```

Local builds read the clone at `F:/R/Packages/marketing/rfm` (or the directory
in `RFM_REPO_DIR`) with `git -C <clone> archive <RFM_DOCS_REF> docs`; the clone
is never written to. CI checks out the same repository and ref into
`.r-src/rfm` and sets `RFM_REPO_DIR=.r-src/rfm`; the workflow reads
`RFM_DOCS_REF` from `tools/build_site.py` so the ref stays in one place.

The copy step:

- excludes Netlify-only files (`_redirects`, `_headers`, `CNAME`,
  `netlify.toml`) and rfm's own `robots.txt` and sitemap files;
- keeps rfm's pages byte-for-byte otherwise, except for one copy-step repair:
  a relative link that climbs out of `/r/` (rfm's `CONTRIBUTING.html` uses
  `../CONDUCT.html`) has the extra `../` dropped so it stays inside `/r/`;
- makes sure every HTML page under `_site/r/` has exactly one
  `rel="canonical"` pointing at its `https://rfm.rsquaredacademy.com/<same
  path>` twin (adding or repairing one only when rfm's page is missing or
  wrong);
- keeps pkgdown's search working because its `search.json` reference stays
  relative (`../search.json`, `search.json`);
- does **not** add `/r/` to the root sitemap index. The canonical home of those
  pages is `rfm.rsquaredacademy.com`, so this domain does not advertise them.
  `noindex` is not needed because the canonical already names the right home.

GitHub Pages serves the artifact's root `_site/404.html` for a missing path.
That covers a missing `/r/` path too: the visitor gets the rfmkit 404, not a
`/r/`-specific one. Locally, `python -m http.server` returns its own plain 404
for the same URL.

### Moving `/r/` to a future R package site

If a future R package gets a published pkgdown site, point `/r/` at it by
changing `RFM_REPO_URL`, `RFM_DOCS_REF` and `RFM_DOCS_URL` in
`tools/build_site.py`, and the `repository`/`path` in the workflow checkout
step. Nothing under `landing/`, `docs/` or `mkdocs.yml` has to change. This is
a documented switch, not a promise that another R package will be published.

## Theme assets

The rsatemplate CSS, JavaScript, site-kit files and 404 source are vendored
unchanged under `docs/assets/rsatemplate/`. The MkDocs-specific mapping lives
in `docs/stylesheets/rsalook.css`; the landing page's shell lives in
`landing/landing.css`. Do not edit the vendored files by hand — update them
with `tools/sync_rsatemplate.py` and run `--check` before committing.
