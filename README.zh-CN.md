# TweenPrint

[English](README.md) · **[在线交互演示](https://antares-ethan.github.io/tweenprint/zh/)** · [离线 HTML](https://github.com/antares-ethan/tweenprint/releases/download/v0.1.0/tweenprint-demo-zh.html) · [下载 Skill 安装包](https://github.com/antares-ethan/tweenprint/releases/download/v0.1.0/tweenprint-0.1.0.zip)

**把一段录屏交给编程助手，拿到可编辑的 CSS 关键帧和能逐帧拖动的对照回放。**

抽屉滑入时有多快，保存提示条又回弹了多少？助手从画面里选出稳定的细节，本地 Python 脚本按时间戳逐帧测量。使用已有 AI 即可，无需另购模型 API。

![左侧为原始录屏，右侧为 CSS 回放，下方曲线显示滑块越过终点后的回弹](docs/demo-zh.gif)

[这段一秒录屏](skills/tweenprint/assets/orbit.mp4) 来自项目自制的[浏览器原型](tools/gesture.html)。滑块向右移动，越过终点 33 个 CSS 像素后回落，最终净位移为 519 像素。**[直接打开在线交互演示](https://antares-ethan.github.io/tweenprint/zh/)**（[英文版](https://antares-ethan.github.io/tweenprint/)），即可在浏览器里拖动时间轴、用方向键逐帧查看并复制 CSS；也可以下载[单文件离线演示](https://github.com/antares-ethan/tweenprint/releases/download/v0.1.0/tweenprint-demo-zh.html)在本地打开。

## 安装

在目标项目根目录运行，按提示选择 Codex 或 Claude Code。

```sh
npx skills add antares-ethan/tweenprint --skill tweenprint
```

视频处理需要单独安装依赖。以下命令适合 macOS 和 Linux，推荐 Python 3.11 或 3.12。

```sh
python3 -m venv "$HOME/.local/share/tweenprint/venv"
P="$HOME/.local/share/tweenprint/venv/bin/python"
"$P" -m pip install -r .agents/skills/tweenprint/requirements.txt
```

Claude Code 的依赖文件可能位于 `.claude/skills/tweenprint/requirements.txt`。如选择用户级安装，请使用家目录中的相应路径。Windows 可用 `py -3.12 -m venv .venv` 建环境，再用 `.venv\Scripts\python.exe -m pip install -r .agents\skills\tweenprint\requirements.txt`。使用自定义环境时，把 Python 路径告诉助手。

在新对话里试试下面任意一句。Claude Code 使用 `/tweenprint`。

```text
$tweenprint 跑内置演示，告诉我回弹峰值在哪一帧。

$tweenprint 提取这段 2 倍屏录屏里「保存成功」提示条的运动，给我 CSS 和不含原画面的回放。
```

## 单独运行

```sh
git clone --depth 1 --branch v0.1.0 https://github.com/antares-ethan/tweenprint.git
cd tweenprint
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python skills/tweenprint/scripts/tweenprint.py demo --lang zh --out artifacts/first
```

打开 `artifacts/first/index.html`。再用附带的 2 倍屏竖屏素材试一次。

```sh
.venv/bin/python skills/tweenprint/scripts/tweenprint.py inspect examples/saved-2x.mov --overview --out artifacts/pick
.venv/bin/python skills/tweenprint/scripts/tweenprint.py track examples/saved-2x.mov --box 70,962,92,92 --dpr 2 --lang zh --out artifacts/toast
```

从 `first.png` 读取目标左上角横纵坐标、宽和高。示例提示条在 800 毫秒内上移了 156 个 CSS 像素。每次运行请用新的输出目录。

- `motion.css` 包含关键帧和减少动态效果的规则。把 `.tweenprint` 加在起始位置的外层容器上，避免覆盖已有变换。
- `motion.json` 保存逐帧坐标、相似度、时间戳、关键帧和插值误差。
- `index.html` 可以离线查看。处理自己的视频时，默认仅展示运动轨迹。

## 测量边界

内置示例从 61 个采样位置提取出 32 个关键帧。关键帧插值与跟踪坐标之间的最大偏差为 1.12 像素。另在 Chrome 中回放 CSS，与[浏览器记录的原始位置](tools/orbit-positions.json)逐帧比较，最大偏差为 1.21 像素。这些结果仅适用于该示例。

支持 MP4、MOV、M4V、WebM 和 GIF。一次跟踪一个外观稳定的细节，分析窗口最多 12 秒、360 个采样点。旋转、缩放、遮挡、重复图标和镜头移动可能干扰匹配。详见[命令说明](skills/tweenprint/references/commands.md)。

脚本在本机处理，宿主助手可能按你的服务方案在云端处理输入。请使用有权分析的录屏。首帧和拼图包含原画面，只有在确认素材适合分享时，才用 `--with-frames` 把预览嵌入报告。

手动安装时将 ZIP 内的 `tweenprint` 文件夹放入 `~/.agents/skills/` 或 `~/.claude/skills/`。从仓库运行 `python3 install.py codex` 可安装到当前用户目录，也可选 `claude` 或 `both`，加 `--project` 可安装到当前项目。安装器会保留已有副本，依赖仍需另装。

[校验值](https://github.com/antares-ethan/tweenprint/releases/download/v0.1.0/SHA256SUMS) · [开发与验证](docs/development.md) · [MIT 许可](LICENSE)
