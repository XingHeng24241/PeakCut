# PeakCut Skill 0.4

[English](peakcut-guide.md) · [简体中文](peakcut-guide.zh-CN.md)

把 peakcut 文件夹放到 ~/.codex/skills/，安装 uv 和含 FFprobe 的 FFmpeg，在新会话中使用。首次运行可能下载 Python、依赖和可选的 Whisper 模型。语音转写在本机 CPU 上运行，无需另购 API。提供源文件路径即可，例如

- 「$peakcut 把访谈.mp4 中超过 1 秒的静音剪掉，两边各留 0.2 秒。」
- 「$peakcut 从直播.mp4 里剪出说到“海边”的句子，前后各留 1 秒。」
- 「$peakcut 保留录像.mp4 的 00:10 到 00:18 和 01:03 到 01:12，合并后生成中文字幕和带可开关字幕的 MP4。」

只分析首条音轨。静音检测可能受背景音乐影响。关键词按整条字幕匹配，识别错字可能漏剪。可指定游戏名或专有名词辅助识别。剪辑后请用成片重新生成字幕。竖屏模式会居中裁切。可选外部视觉筛选需要单独授权，最多发送 20 张灰度拼图和剪辑要求，截图可能包含昵称或聊天记录。通过本机环境变量 PEAKCUT_API_URL、PEAKCUT_MODEL 和 PEAKCUT_API_KEY 配置兼容 Chat Completions 的完整 HTTPS 地址、视觉模型和密钥。不要在聊天中提供密钥。
