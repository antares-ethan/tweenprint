"""Verify the static GitHub Pages demo bundle and workflow stay in sync."""
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
TEMPLATE = ROOT / "skills" / "tweenprint" / "assets" / "report.html"
WORKFLOW = ROOT / ".github" / "workflows" / "pages.yml"
REPO_URL = "https://github.com/antares-ethan/tweenprint"


def load_builder():
    spec = importlib.util.spec_from_file_location("build_pages", ROOT / "tools" / "build_pages.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class PagesDemo(unittest.TestCase):
    def test_prebuilt_pages_bundle_is_subpath_safe_and_complete(self):
        en_html = (SITE / "index.html").read_text(encoding="utf-8")
        zh_html = (SITE / "zh" / "index.html").read_text(encoding="utf-8")
        data_js = (SITE / "demo-data.js").read_text(encoding="utf-8")

        for name, html, data_src, alt_href in (
            ("index.html", en_html, 'src="demo-data.js"', 'href="zh/"'),
            ("zh/index.html", zh_html, 'src="../demo-data.js"', 'href="../"'),
        ):
            self.assertIn(data_src, html, name)
            self.assertIn(alt_href, html, name)
            self.assertIn(f'href="{REPO_URL}"', html, name)
            self.assertIn('rel="icon" type="image/svg+xml" href="data:image/svg+xml,', html, name)
            self.assertIn("script-src 'self' 'unsafe-inline'", html, name)
            self.assertNotIn("@@DATA@@", html, name)
            self.assertNotIn(str(ROOT), html, name)
            self.assertIsNone(re.search(r'(?:href|src)="/', html), f"Root-relative URL in {name}")

        prefix = "window.__TWEENPRINT_DEMO__="
        self.assertTrue(data_js.startswith(prefix))
        self.assertTrue(data_js.rstrip().endswith(";"))
        payload = json.loads(data_js[len(prefix):].rstrip()[:-1])
        self.assertTrue(payload["demo"])
        self.assertEqual(len(payload["samples"]), 61)
        self.assertEqual(len(payload["previews"]), 61)
        self.assertTrue(all(p.startswith("data:image/webp;base64,") for p in payload["previews"]))
        self.assertAlmostEqual(payload["duration"], 1000, delta=0.1)
        self.assertAlmostEqual(payload["samples"][-1]["x"], 519, delta=1)
        self.assertAlmostEqual(payload["overshoot"], 33, delta=1.5)
        self.assertLessEqual(payload["error"], 1.26)
        self.assertLess(len(payload["keys"]), 35)
        self.assertIn("@keyframes tweenprint-move", payload["css"])
        self.assertIn(".tweenprint", payload["css"])

    def test_pages_html_matches_current_report_template(self):
        builder = load_builder()
        template = TEMPLATE.read_text(encoding="utf-8")
        self.assertEqual((SITE / "index.html").read_text(encoding="utf-8"),
                         builder.render_page(template, "en"))
        self.assertEqual((SITE / "zh" / "index.html").read_text(encoding="utf-8"),
                         builder.render_page(template, "zh"))

    def test_pages_workflow_uses_official_actions_with_least_privilege(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        for expected in (
            "contents: read",
            "pages: write",
            "id-token: write",
            "actions/configure-pages@v5",
            "actions/upload-pages-artifact@v3",
            "actions/deploy-pages@v4",
            "path: site",
        ):
            self.assertIn(expected, workflow)
