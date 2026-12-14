# PeakCut

[简体中文](README.zh-CN.md) · [Skill guide](peakcut-guide.md) · [Windows editor](desktop.md)

Turn a long recording into a short reel with a local command or a Codex prompt. Review three frames from each candidate, choose the moments you want, and export without scanning twice.

[![Night lights, aurora and the ISS](demo/orbit.jpg)](demo/orbit.mp4)

**[Watch the 25-second cut](https://raw.githubusercontent.com/XingHeng24241/PeakCut/main/demo/orbit.mp4)** · 171 seconds of source footage → 14 automatic candidates → 5 reviewed picks. Silent 720p MP4 with short fades.

Footage by NASA Johnson, [Earth Illuminated – ISS Time-lapse Photography](https://commons.wikimedia.org/wiki/File:Earth_Illuminated-_ISS_Time-lapse_Photography.webm), listed as US public domain. PeakCut selected candidate windows. The final five were chosen after reviewing the strips. The original audio and credits were omitted. No NASA affiliation or endorsement.

## Try it

Install uv and FFmpeg with FFprobe. Clone this repository, then run these commands from its root. First use may download Python and dependencies.

```sh
uv run --script peakcut/scripts/cut.py recording.mp4 --review picks --count 8 --seconds 6
uv run --script peakcut/scripts/cut.py recording.mp4 --reuse picks --pick 1 3 --fade 0.3 --out reel.mp4
```

Open the numbered JPEGs in picks and substitute your chosen IDs. Use a new output path. For the demo, use the linked original WebM with 14 candidates, 5 seconds each, then select IDs 2, 5, 8, 10 and 12 with `--mute --fade 0.32`. Decoder differences can affect candidate ordering.

## Use as a Codex Skill

Copy the [peakcut](peakcut) directory to `~/.codex/skills/`. Start a new session and try one of these prompts.

- “$peakcut Find five active moments in match.mp4 and export a 30-second montage.”
- “$peakcut Keep the parts of interview.mp4 where I mention the ocean, including five seconds before each sentence.”
- “$peakcut Trim long pauses from talk.mp4 and add selectable English captions.”

Activity scoring uses motion, audio and per-recording clustering. It can miss quiet plays. Fixed HUD matching, timestamp cuts, silence trimming, local Whisper subtitles and vertical cropping are available. Optional vision review sends grayscale strips to a provider only when enabled. See [setup and privacy](peakcut-guide.md).

Run the tests with Python 3.12, NumPy and FFmpeg using `python -m unittest -v`.
