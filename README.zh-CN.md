# PeakCut

[English](README.md) · [Skill 使用指南](peakcut-guide.zh-CN.md) · [Windows 桌面版](desktop.zh-CN.md)

一句话剪出游戏高光、直播片段或播客。先看每个候选段的三帧彩色预览，再按编号导出，选片后无需重新扫描录像。

[![城市灯光、极光和空间站](demo/orbit.jpg)](demo/orbit.mp4)

**[观看 25 秒样片](https://raw.githubusercontent.com/XingHeng24241/PeakCut/main/demo/orbit.mp4)** · 171 秒原片 → 14 个自动候选段 → 看过预览后选出 5 段。成片为 720p 静音 MP4，每段带淡入淡出。

素材由 NASA Johnson 拍摄，[原片页面](https://commons.wikimedia.org/wiki/File:Earth_Illuminated-_ISS_Time-lapse_Photography.webm)标注为美国公有领域。样片去掉原音轨和片尾，项目与 NASA 无隶属或背书关系。

## 快速试用

准备好 uv 和带 FFprobe 的 FFmpeg，下载仓库后在根目录运行。首次可能下载 Python 和依赖。

```sh
uv run --script peakcut/scripts/cut.py recording.mp4 --review picks --count 8 --seconds 6
uv run --script peakcut/scripts/cut.py recording.mp4 --reuse picks --pick 1 3 --fade 0.3 --out reel.mp4
```

打开 picks 文件夹，按预览图编号替换 1 和 3。导出时使用新文件名。复现上方样片时使用原始 WebM，设为 14 段，每段 5 秒，选择 2、5、8、10、12，添加 `--mute --fade 0.32`。不同解码器可能影响候选顺序。

## 作为 Codex Skill 使用

把 [peakcut](peakcut) 文件夹复制到 `~/.codex/skills/`，在新会话中输入：

- 「$peakcut 从比赛.mp4 中挑出五个活跃时刻，合成 30 秒集锦。」
- 「$peakcut 把访谈.mp4 里提到海边的句子剪出来，每句向前多留五秒。」
- 「$peakcut 去掉演讲.mp4 中的长停顿，再生成可开关的中文字幕。」

活跃度评分综合画面变化、声音和当前录像的聚类结果，可能漏掉安静的精彩操作。支持固定图标匹配、按时间剪辑、静音裁剪、本地 Whisper 字幕及竖屏裁切。可选外部视觉服务仅在启用时接收灰度拼图。[配置与隐私说明](peakcut-guide.zh-CN.md)
