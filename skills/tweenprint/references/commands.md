# Running TweenPrint

Resolve `S` to the installed skill directory containing SKILL.md. Use the interpreter selected by the user. Otherwise look for `$HOME/.local/share/tweenprint/venv/bin/python`, the project virtual environment or a compatible active Python with the packages in [requirements.txt](../requirements.txt). The script does not download dependencies or send clips anywhere. The example paths below assume a POSIX shell and a working area outside version control.

```sh
P="$HOME/.local/share/tweenprint/venv/bin/python"
if [ ! -x "$P" ]; then P=python3; fi
"$P" "$S/scripts/tweenprint.py" demo --lang zh --out demo-motion
"$P" "$S/scripts/tweenprint.py" inspect clip.mov --overview --out preview
"$P" "$S/scripts/tweenprint.py" track clip.mov --box 80,193,64,64 --lang zh --out measured-motion
```

Choose a fresh output folder per command. For setup on a new machine, use Python 3.11 or 3.12 in a separate environment and `python -m pip install -r "$S/requirements.txt"`. On Windows use the environment's `Scripts/python.exe`. Keep both scripts together. Video decoding and tracking use separate processes.

- **inspect** writes `first.png` and optionally `overview.jpg` with up to six timestamps. Coordinates in the sheet are scaled. Choose the box from **first.png**, at the top left corner of the detail, in the order x, y, width, height. Minimum 10 × 10. The working frame is capped at 1280 on its longest edge. Keep enough internal contrast. Do not include a large patch of fixed background.
- **track** accepts the same inclusive `--start-ms` and `--end-ms` window as inspect. Match the start time of the inspection. Timestamps are measured from the first video frame. Select a window of up to 12 seconds and 360 retained frames. Use `--stride 2` to measure alternate frames. Skipping frames can hide a peak. Long recordings should be trimmed first. Local MP4, MOV, M4V, WebM and GIF files are accepted.
- **Viewport units** use `--dpr 2` for a recording with two captured pixels per CSS pixel. Default 1. The working-image resize is compensated automatically. `--tolerance 1.25` is the default keyframe reduction tolerance in CSS pixels, with 0 retaining all points needed for an exact sampled replay. `--lang zh` and `--lang en` set the report language.
- **Output** includes `motion.css`, `motion.json` and `index.html`. CSS uses a linear interpolation between measured positions and ends at the final offset. Timings include any holds inside the selected window. The report's overshoot is peak excess along the start-to-end axis. Near-zero final displacement has no stable axis. The slider follows the recording times. The replay includes real video thumbnails only in the demo or with `--with-frames`.
- **Interpretation** uses one stable template. The match score measures visual similarity. A repeated icon, an obstruction, weak detail or a still image can trigger a stop. No 3D transform, opacity, scale, code provenance or original Bézier handle is inferred.
