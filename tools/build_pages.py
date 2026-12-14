#!/usr/bin/env python3
"""Build a compact GitHub Pages site from the bundled TweenPrint demo."""
import argparse
import base64
import io
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "tweenprint"
CLI = SKILL / "scripts" / "tweenprint.py"
DECODE = SKILL / "scripts" / "decode.py"
CLIP = SKILL / "assets" / "orbit.mp4"
TEMPLATE = SKILL / "assets" / "report.html"
REPO_URL = "https://github.com/antares-ethan/tweenprint"
WEBP_QUALITY = 82
WEBP_METHOD = 6

FAVICON_SVG = (
    "data:image/svg+xml,"
    "%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20viewBox='0%200%2036%2036'%3E"
    "%3Crect%20width='36'%20height='36'%20rx='9'%20fill='%23111413'/%3E"
    "%3Cpath%20d='M5%2026C13%2026%2011%208%2020%208S24%2020%2031%2015'"
    "%20fill='none'%20stroke='%23c3f981'%20stroke-width='3.5'%20stroke-linecap='round'/%3E"
    "%3Ccircle%20cx='5'%20cy='26'%20r='2.8'%20fill='%23c3f981'/%3E"
    "%3Ccircle%20cx='20'%20cy='8'%20r='3.6'%20fill='%23c3f981'/%3E"
    "%3C/svg%3E"
)

HOSTED_CSS = (
    "\na.logo{color:inherit;text-decoration:none}a.logo:hover{opacity:.88}"
    "\n.navlink{color:var(--muted);text-decoration:none;font:500 13px/1 var(--mono);"
    "padding:8px 10px;border:1px solid transparent;border-radius:8px;min-height:44px;"
    "display:inline-flex;align-items:center;"
    "transition:color .15s,border-color .15s,background .15s}"
    "\n.navlink:hover{color:var(--ink);border-color:var(--line);background:#1b201d}"
    "\nfooter a{color:var(--ink);text-decoration:none;border-bottom:1px solid var(--line)}"
    "footer a:hover{color:var(--accent);border-color:var(--accent)}"
    "\n.foot-meta{display:inline-flex;align-items:center;gap:8px;flex-wrap:wrap}"
    "\n@media(max-width:480px){.gh-top{display:none}.actions{gap:6px}"
    ".navlink{padding:6px 8px;font-size:12px}}"
)

CSP_OLD = (
    '<meta http-equiv="Content-Security-Policy" content="'
    "default-src 'none'; img-src data:; style-src 'unsafe-inline'; "
    "script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'\">"
)
CSP_NEW = (
    '<meta http-equiv="Content-Security-Policy" content="'
    "default-src 'none'; img-src data:; style-src 'unsafe-inline'; "
    "script-src 'self' 'unsafe-inline'; base-uri 'none'; form-action 'none'\">"
)
HEADER_OLD = (
    '<header><div class="logo"><svg viewBox="0 0 36 36" fill="none" aria-hidden="true">'
    '<path d="M4 27C13 27 10 7 20 7S24 20 33 15" stroke="currentColor" stroke-width="3.5" '
    'stroke-linecap="round"/><circle cx="4" cy="27" r="3" fill="currentColor"/>'
    '<circle cx="20" cy="7" r="4" fill="currentColor"/></svg>TweenPrint</div>\n'
    '<button id="copy"><svg viewBox="0 0 24 24" aria-hidden="true">'
    '<rect x="8" y="8" width="12" height="13" rx="2"/><path d="M15 5V3H4v13h1"/></svg>'
    '<span id="copyLabel">Copy CSS</span></button></header>'
)
FOOTER_OLD = '<footer><span id="metric"></span><span id="offline"></span></footer>'
DATA_TAG_OLD = '<script type="application/json" id="data">@@DATA@@</script>'
DATA_PARSE_OLD = "const d=JSON.parse($('data').textContent),"


def replace_once(text: str, old: str, new: str, label: str) -> str:
    if text.count(old) != 1:
        raise ValueError(f"Expected exactly one {label} marker in report.html")
    return text.replace(old, new, 1)


def decode_webp_previews() -> list[str]:
    """Decode orbit.mp4 via decode.py and encode compact 640px WebP data URIs."""
    import cv2
    import numpy as np
    from PIL import Image

    cmd = [sys.executable, str(DECODE), str(CLIP.resolve()), "0", "1e12", "1", "360"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    previews: list[str] = []
    assert proc.stdout is not None and proc.stderr is not None
    try:
        for header in iter(proc.stdout.readline, b""):
            meta = json.loads(header)
            shape = (meta["h"], meta["w"], 3)
            size = math.prod(shape)
            raw = proc.stdout.read(size)
            if len(raw) != size:
                raise ValueError("Incomplete video frame while building Pages previews.")
            rgb = np.frombuffer(raw, dtype=np.uint8).reshape(shape)
            width = min(rgb.shape[1], 640)
            height = max(1, round(rgb.shape[0] * width / rgb.shape[1]))
            small = cv2.resize(rgb, (width, height), interpolation=cv2.INTER_AREA)
            buf = io.BytesIO()
            Image.fromarray(small).save(
                buf, format="WEBP", quality=WEBP_QUALITY, method=WEBP_METHOD
            )
            previews.append(
                "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
            )
        stderr = proc.stderr.read().decode("utf-8", "replace").strip()
        if proc.wait():
            raise ValueError(stderr or "Decoder failed while building Pages previews.")
    finally:
        proc.stdout.close()
        proc.stderr.close()
        if proc.poll() is None:
            proc.terminate()
            proc.wait()
    return previews


def render_page(template: str, lang: str) -> str:
    zh = lang == "zh"
    html_lang = "zh-CN" if zh else "en"
    title = "TweenPrint — 在线交互演示" if zh else "TweenPrint — Live Interactive Demo"
    desc = (
        "逐帧拖动对照原始录屏与还原的 CSS 关键帧，查看位移与超调曲线，并一键复制 CSS。"
        if zh
        else "Scrub a real UI recording side-by-side against reconstructed CSS keyframes, "
        "inspect the displacement curve, and copy the CSS."
    )
    en_href = "../" if zh else "./"
    zh_href = "./" if zh else "zh/"
    other_href = "../" if zh else "zh/"
    other_lang = "en" if zh else "zh-CN"
    other_label = "EN" if zh else "中文"
    copy_label = "复制 CSS" if zh else "Copy CSS"
    data_src = "../demo-data.js" if zh else "demo-data.js"

    head_meta = (
        f"<title>{title}</title>\n"
        f'<meta name="description" content="{desc}">\n'
        f'<link rel="icon" type="image/svg+xml" href="{FAVICON_SVG}">\n'
        f'<link rel="alternate" hreflang="en" href="{en_href}">\n'
        f'<link rel="alternate" hreflang="zh-CN" href="{zh_href}">'
    )
    header_new = (
        f'<header><a class="logo" href="{REPO_URL}">'
        '<svg viewBox="0 0 36 36" fill="none" aria-hidden="true">'
        '<path d="M4 27C13 27 10 7 20 7S24 20 33 15" stroke="currentColor" stroke-width="3.5" '
        'stroke-linecap="round"/><circle cx="4" cy="27" r="3" fill="currentColor"/>'
        '<circle cx="20" cy="7" r="4" fill="currentColor"/></svg>TweenPrint</a>\n'
        f'<div class="actions"><a class="navlink" href="{other_href}" hreflang="{other_lang}">'
        f'{other_label}</a><a class="navlink gh-top" href="{REPO_URL}">GitHub</a>'
        '<button id="copy"><svg viewBox="0 0 24 24" aria-hidden="true">'
        '<rect x="8" y="8" width="12" height="13" rx="2"/><path d="M15 5V3H4v13h1"/></svg>'
        f'<span id="copyLabel">{copy_label}</span></button></div></header>'
    )
    footer_new = (
        '<footer><span id="metric"></span>'
        '<span class="foot-meta"><span id="offline"></span>'
        f'<span aria-hidden="true">·</span><a href="{REPO_URL}">GitHub</a>'
        "</span></footer>"
    )

    page = template
    page = replace_once(page, '<html lang="en"><head>', f'<html lang="{html_lang}"><head>', "html")
    page = replace_once(page, CSP_OLD, CSP_NEW, "CSP")
    page = replace_once(page, "<title>TweenPrint</title>", head_meta, "title")
    page = replace_once(page, "\n</style>", HOSTED_CSS + "\n</style>", "style")
    page = replace_once(page, HEADER_OLD, header_new, "header")
    page = replace_once(page, FOOTER_OLD, footer_new, "footer")
    page = replace_once(page, DATA_TAG_OLD, f'<script src="{data_src}"></script>', "data tag")
    page = replace_once(
        page,
        DATA_PARSE_OLD,
        f"const d=Object.assign({{}},window.__TWEENPRINT_DEMO__,{{lang:'{lang}'}}),",
        "data parse",
    )
    return page


def build_site(out_dir: Path) -> dict[str, int]:
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        demo_dir = work / "demo"
        subprocess.run(
            [sys.executable, str(CLI), "demo", "--lang", "en", "--out", str(demo_dir)],
            check=True,
            stdout=subprocess.PIPE,
            text=True,
        )
        report = json.loads((demo_dir / "motion.json").read_text(encoding="utf-8"))
        css = (demo_dir / "motion.css").read_text(encoding="utf-8")

    previews = decode_webp_previews()
    if len(previews) != len(report["samples"]):
        raise ValueError(
            f"Preview frame count ({len(previews)}) != sample count ({len(report['samples'])})"
        )

    payload = dict(**report, previews=previews, css=css)
    payload_json = json.dumps(payload, separators=(",", ":")).replace("<", "\\u003c")
    data_js = f"window.__TWEENPRINT_DEMO__={payload_json};\n"

    template = TEMPLATE.read_text(encoding="utf-8")
    en_html = render_page(template, "en")
    zh_html = render_page(template, "zh")

    for name, content in (("demo-data.js", data_js), ("index.html", en_html), ("zh/index.html", zh_html)):
        if "@@DATA@@" in content or str(ROOT) in content:
            raise ValueError(f"Incomplete or path-dependent Pages output: {name}")

    stage = out_dir.parent / (out_dir.name + ".tmp")
    if stage.exists():
        shutil.rmtree(stage)
    (stage / "zh").mkdir(parents=True)
    files = {
        "index.html": en_html.encode("utf-8"),
        "zh/index.html": zh_html.encode("utf-8"),
        "demo-data.js": data_js.encode("utf-8"),
    }
    for rel, raw in files.items():
        (stage / rel).write_bytes(raw)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    stage.rename(out_dir)
    return {rel: len(raw) for rel, raw in files.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT / "site",
        help="Output directory for GitHub Pages (default: site/)",
    )
    args = parser.parse_args()
    sizes = build_site(args.out.resolve())
    total = sum(sizes.values())
    for rel, nbytes in sizes.items():
        print(f"{rel:16s} {nbytes:>9,} bytes")
    print(f"{'TOTAL':16s} {total:>9,} bytes ({total / 1024:.1f} KiB)")


if __name__ == "__main__":
    main()
