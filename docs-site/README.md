# rfmkit website layout

The published site is one GitHub Pages artifact served at
<https://rfmkit.rsquaredacademy.com/> from the `docs` workflow
(`.github/workflows/docs.yml`). It has three language-scoped sections:

| Path  | What it is | Built from |
| ----- | ---------- | ---------- |
| `/`   | Short landing page: what rfmkit does, with a button to `/py/` | `landing/` (plain static HTML) |
| `/py/`| The Python package documentation (MkDocs Material + rfmkit theme) | `mkdocs.yml`, `docs/` |
| `/r/` | **Reserved** for the R package documentation. Nothing is built or deployed today. | — |

`/` and `/py/` are built together by `tools/build_site.py`; `mkdocs.yml` alone
still builds only the Python docs (`mkdocs build --strict`).

## Build and preview

```bash
python tools/build_site.py
python -m http.server 4197 --directory _site
```

Then open <http://127.0.0.1:4197/>. `_site/` and `.langs-tmp/` are ignored by
git.

`tools/build_site.py` does, in order:

1. runs `mkdocs build --strict --site-dir _site/py` (the `site_url` is
   `https://rfmkit.rsquaredacademy.com/py/`, so canonical links and the MkDocs
   sitemap are `/py/`-scoped);
2. copies `landing/index.html`, `landing/404.html` and `landing/landing.css`
   into `_site/`, and copies the vendored `docs/assets/` tree plus
   `docs/stylesheets/brand.css` to `_site/assets/` so the landing page and the
   root 404 do not depend on the MkDocs build paths;
3. moves `docs/CNAME` to the artifact root;
4. writes `robots.txt`, the root sitemap index (`sitemap.xml`), the landing
   sitemap (`sitemap-landing.xml`) and a compressed copy of the Python
   sitemap;
5. generates a redirect stub at each old top-level URL from the MkDocs output
   (`get-started/`, `reference/…`, `differences-from-r/`, `changelog/`). The
   docs home page is skipped because `/` is the landing page; `/py/` needs no
   stub. A new docs page automatically gets a stub on the next build.

The old URLs are static stubs rather than HTTP redirects because GitHub Pages
does not support server-side redirects. Each stub has a meta refresh, the
canonical `/py/` URL and `noindex`.

## Adding the R documentation at `/r/`

Nothing under `/r/` is built now. When the R package is ready, a pkgdown site
can be dropped in without changing the Python section:

1. Generate the pkgdown site with the same rsatemplate look (the vendored
   files are in `docs/assets/rsatemplate/`; `tools/sync_rsatemplate.py`
   records their source commit).
2. Set pkgdown's `url` to `https://rfmkit.rsquaredacademy.com/r/` so its
   canonical links and its own `r/sitemap.xml` are `/r/`-scoped.
3. Add a step to `tools/build_site.py` that copies the pkgdown output to
   `_site/r/` before the artifact is uploaded (keep the copy out of `_site/py`
   and the root).
4. Add `<sitemap><loc>https://rfmkit.rsquaredacademy.com/r/sitemap.xml</loc></sitemap>`
   to the root sitemap index. The pkgdown site owns its sitemap; the root
   index only lists it.
5. Add redirects only if R documentation URLs change; GitHub Pages still has
   no server redirects, so use the same meta-refresh stub pattern.
6. Do not add a top-level `/r/` link to the landing page until the section
   exists; the current brief is deliberately silent about R software dates.

The hosting choice for the R section is still open:

- **This repository's Pages artifact.** Build pkgdown in the same `Docs`
  workflow (R is available through `r-lib/actions/setup-r`) and merge its
  output into `_site/r/`. One domain, one deploy, but the Python and R builds
  then share a workflow and a failure in one blocks both.
- **A separate site repository.** The R package repository (or a small site
  repository) publishes the pkgdown site on its own Pages site. A single
  GitHub Pages site cannot serve `/r/` from a second Pages site without a
  proxy, so this needs a fronting host or a copy step in this repository.
- **Netlify (or another host with rewrites/proxying).** Netlify can serve `/`
  and `/py/` from this artifact and proxy `/r/` to the pkgdown deployment.
  This adds a second hosting vendor and DNS work for the custom domain.

Whichever option is chosen, keep the invariants above: `/` landing, `/py/`
Python docs, `/r/` R docs, one root sitemap index, `/`- and `/py/`-correct
canonicals, and the root 404 covering all sections.

## Theme assets

The rsatemplate CSS, JavaScript, site-kit files and 404 source are vendored
unchanged under `docs/assets/rsatemplate/`. The MkDocs-specific mapping lives
in `docs/stylesheets/rsalook.css`; the landing page's shell lives in
`landing/landing.css`. Do not edit the vendored files by hand — update them
with `tools/sync_rsatemplate.py` and run `--check` before committing.
