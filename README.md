# TweenPrint

[简体中文](README.zh-CN.md) · **[Live interactive demo](https://antares-ethan.github.io/tweenprint/)** · [Offline HTML](https://github.com/antares-ethan/tweenprint/releases/download/v0.1.0/tweenprint-demo-en.html) · [Skill ZIP](https://github.com/antares-ethan/tweenprint/releases/download/v0.1.0/tweenprint-0.1.0.zip)

**Give your coding assistant a screen recording. Get editable CSS keyframes and a replay you can scrub.**

A drawer glides into place. A save confirmation bounces back. When the original timing is missing, TweenPrint measures the movement of a stable detail in the clip and reconstructs its translation. Your assistant selects the target. A local Python script measures the frames. No separate model key is needed.

![The original UI recording and live CSS replay move together as the displacement curve updates](docs/demo-en.gif)

The demo uses [a one-second recording](skills/tweenprint/assets/orbit.mp4) of an [original browser prototype](tools/gesture.html). The marker travels 519 CSS pixels to the right, past its endpoint by 33 pixels before settling. **[Try the live interactive demo](https://antares-ethan.github.io/tweenprint/)** in your browser to drag the timeline, step with the arrow keys, and copy the CSS — or download the [offline HTML report](https://github.com/antares-ethan/tweenprint/releases/download/v0.1.0/tweenprint-demo-en.html) to open locally.

## Install the skill

For a project using Codex or Claude Code, run this from its root and choose your assistant.

```sh
npx skills add antares-ethan/tweenprint --skill tweenprint
```

Install the video dependencies separately. This example uses a dedicated environment on macOS or Linux with Python 3.11 or 3.12. If you chose a user-level installation, use the requirements file in that copy.

```sh
python3 -m venv "$HOME/.local/share/tweenprint/venv"
P="$HOME/.local/share/tweenprint/venv/bin/python"
"$P" -m pip install -r .agents/skills/tweenprint/requirements.txt
```

For Claude Code, use `.claude/skills/tweenprint/requirements.txt` if that is your installation path. On Windows use `py -3.12 -m venv .venv`, then `.venv\Scripts\python.exe -m pip install -r .agents\skills\tweenprint\requirements.txt`. Tell the assistant where the interpreter is if you use a custom environment.

In a fresh session, attach a short clip and try either prompt. With Claude Code use `/tweenprint`.

```text
$tweenprint Run the built-in demo. Show me where the rebound peaks.

$tweenprint Measure how the Saved toast moves in this 2× recording.
Give me CSS and a replay without source images.
```

## Run the CLI without an assistant

The same scripts work in a checkout. Choose a fresh output folder for each command.

```sh
git clone --depth 1 --branch v0.1.0 https://github.com/antares-ethan/tweenprint.git
cd tweenprint
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python skills/tweenprint/scripts/tweenprint.py demo --out artifacts/first
```

Open `artifacts/first/index.html`. Try the second fixture, a portrait recording with two captured pixels per CSS pixel.

```sh
.venv/bin/python skills/tweenprint/scripts/tweenprint.py inspect examples/saved-2x.mov --overview --out artifacts/pick
.venv/bin/python skills/tweenprint/scripts/tweenprint.py track examples/saved-2x.mov --box 70,962,92,92 --dpr 2 --out artifacts/toast
```

Use the coordinates of a stable detail on `first.png` in the order x, y, width, height. The contact sheet helps choose a time window. The toast moves up 156 CSS pixels over 800 ms in this example.

| Output | Use it for |
| --- | --- |
| `motion.css` | Apply the `.tweenprint` class to an untransformed wrapper at the starting position. The stylesheet includes a reduced motion rule. |
| `motion.json` | Inspect timestamps, measured positions, similarity scores, retained keyframes and interpolation error. |
| `index.html` | Compare both tracks offline. Source thumbnails are opt-in for your own clips. |

### Reading the numbers

In the bundled demo, 61 measured positions become 32 keyframes at the default 1.25 px tolerance. The maximum interpolation error against those positions is 1.12 px. In a separate Chrome check, the replay deviated by **1.21 px at most** from the 61 original browser positions. These figures describe this clip only. See [the reference coordinates](tools/orbit-positions.json) and [the browser test](tools/browser.mjs).

Use a short local MP4, MOV, M4V, WebM or GIF with a single distinct target. The tracker measures translation. Rotation, scaling, occlusion, repeated icons and camera movement can spoil a match. Keep to 12 seconds and 360 samples. For a longer video, select a smaller time range. See [the command guide](skills/tweenprint/references/commands.md).

### Privacy and installation choices

The helper reads files locally. Your assistant may process inputs remotely under your existing plan. Use clips you have permission to analyze. Preview images include their original content. The default custom report stores only motion data. Use `--with-frames` only for material you are comfortable sharing.

For a manual install, extract the [ZIP](https://github.com/antares-ethan/tweenprint/releases/download/v0.1.0/tweenprint-0.1.0.zip) into `~/.agents/skills/` or `~/.claude/skills/`. From a clone, `python3 install.py codex` copies the skill for the current user. Choose `claude` or `both` as needed. Add `--project` to target the current directory. Existing installations are preserved. The installer leaves dependency setup to you. [SHA-256 checksums](https://github.com/antares-ethan/tweenprint/releases/download/v0.1.0/SHA256SUMS) cover the ZIP and both reports.

[Development and verification](docs/development.md) · [MIT license](LICENSE)
