# Development and verification

From a clean checkout use Python 3.11 or 3.12 in a virtual environment, Node 24 and Chrome. The browser tooling is separate from the installed skill. Use a new output directory when repeating any demo or packaging command.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python tools/package.py
npm ci --prefix tools --ignore-scripts --no-fund --no-audit
python skills/tweenprint/scripts/tweenprint.py demo --out artifacts/en
python skills/tweenprint/scripts/tweenprint.py demo --lang zh --out artifacts/zh
node tools/browser.mjs artifacts/en
node tools/browser.mjs artifacts/zh
```

The package script reads the version from the CLI and includes only an explicit list of runtime files and the license. It extracts the ZIP into a temporary folder, runs both demos from the extracted copy, then writes standalone reports and SHA-256 checksums to `dist/`. The installer tests exercise both host layouts and verify that an existing installation survives a repeat request.

The browser checks run offline with the system Chrome channel. They cover all reference frame times, the playback and seeking controls, the CSS copy fallback and five viewport widths. Run `node tools/record.mjs` to refresh both README GIFs from **only the built-in demos**. The recording uses a compact view of the actual report. The GIF samples every second frame and holds the peak for inspection. Use the HTML to inspect the actual timing.

## Motion fixtures

The [prototype](../tools/gesture.html) is original. The fixture recorder sets the Web Animations clock before capturing each browser frame. [The reference positions](../tools/orbit-positions.json) are measured with `getBoundingClientRect` at capture time, independently of the tracker. The browser test compares the CSS transform against this reference. A maximum error under 2 CSS pixels is required on this fixture.

To regenerate the clip intentionally in a clean checkout, run `node tools/capture.mjs` followed by `python tools/encode_clip.py`. Inspect the fresh `artifacts/orbit-positions.json` and update the reference coordinates alongside the recording if the original trajectory changed. The second example is an independent, synthetic portrait recording with a 2× scale. Neither fixture contains a real user session.

## Release check

The manually triggered [release workflow](../.github/workflows/checks.yml) runs tests and packages on Linux, macOS and Windows. Linux also exercises the reports in a browser and checks the archive digests.

## Live GitHub Pages demo

Run `python tools/build_pages.py` to rebuild the compact bilingual `site/` bundle (`site/index.html`, `site/zh/index.html`, and shared `site/demo-data.js` with WebP previews) whenever `skills/tweenprint/assets/report.html` or `skills/tweenprint/assets/orbit.mp4` changes. The [Pages workflow](../.github/workflows/pages.yml) publishes `site/` directly without installing OpenCV or Python dependencies in CI.
