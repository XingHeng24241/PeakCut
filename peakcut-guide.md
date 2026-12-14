# PeakCut Skill 0.4

[English](peakcut-guide.md) · [简体中文](peakcut-guide.zh-CN.md)

Place peakcut under ~/.codex/skills/, install uv and FFmpeg with FFprobe, and open a new session. First use may download Python, dependencies and optional Whisper weights. Transcription runs on your CPU. No separate API key is required.

- “$peakcut Remove silences longer than one second in interview.mp4. Leave 0.2 seconds on each side.”
- “$peakcut Extract sentences containing ocean from stream.mp4, with one second of context on each side.”
- “$peakcut Keep 00:10–00:18 and 01:03–01:12 of video.mp4. Merge and add selectable English captions.”

Only the first audio track is processed. Music can mask pauses. Keywords match whole subtitle cues. Vocabulary hints may help with names. Transcribe the edited video for final captions. Portrait output uses a center crop.

Optional external vision selection sends up to 20 grayscale strips and your goal with explicit permission. Screenshots may contain names and chat. Set PEAKCUT_API_URL to the full HTTPS Chat Completions endpoint, PEAKCUT_MODEL to a vision model and PEAKCUT_API_KEY via your local environment. Keep secrets out of chat.
