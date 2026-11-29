# davinderverma.ca

A static portfolio. Reading a project, following links, and viewing its images do not require JavaScript. There is no client router, tracking script, external font request, or server-side rendering dependency.

## Edit and verify

- `_src/projects.json` is the ordered project catalog. It supplies the homepage cards and earlier-work links, page metadata, repository links, and sitemap entries. A `cover` makes a project featured; otherwise it has `list_tags`.
- `_src/projects/<slug>.html` contains the rich body of a project. Preserve its slug to preserve incoming URLs. `_src/home.html` contains the homepage sections; `_src/layout.html`, `project.html`, and `card.html` are the shared templates.
- `css/style.css` and `js/script.js` are served as-is, with content-based query versions. The same-origin font files and licenses live under `fonts/`. Original images are retained; featured thumbnails have small and large WebP alternatives with a JPEG fallback.

```sh
python3 _tools/build.py             # writes only changed outputs
python3 _tools/build.py --check     # read-only drift check
python3 -m unittest discover -s _tests
python3 -m http.server --bind 127.0.0.1 8080
```

The root HTML files and `sitemap.xml` are the publishable outputs. Keep them alongside the source so the existing branch-based GitHub Pages setup still works without a different deployment pipeline. No Python or npm packages are needed for the build or static tests. Set `lastmod` to the project's actual content update date, not the build date.

Optional browser gate: with Python Playwright and its Chromium installed, run `python3 _tests/browser_smoke.py`. To use a locally installed Chrome instead, set `PORTFOLIO_CHROME` to its executable. The check uses a temporary browser profile and a loopback server; it exercises project navigation, keyboard image zoom, desktop/mobile cover selection, and reading with JavaScript disabled. It fails on external page requests or browser errors.

To add or replace a featured cover, keep a square 720px JPEG original and generate its two alternatives (`cwebp` is only needed when changing images):

```sh
cover=img/projects/open-tts-cover.jpg
for width in 360 720; do
  cwebp -quiet -m 6 -q 82 -resize "$width" 0 "$cover" -o "${cover%.jpg}-${width}.webp"
done
```
