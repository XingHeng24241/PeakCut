# PeakCut 0.2

[English](desktop.md) · [简体中文](desktop.zh-CN.md)

Find highlights in local game recordings. Pick peaks automatically or mark one recurring on-screen cue to find similar moments. No cloud account, API key or GPU required.

![English editor with two detected cues](preview-en.png)

## Windows quick start

1. Install FFmpeg with FFprobe, FFplay and libx264 using `winget install Gyan.FFmpeg`. Reopen your terminal after installation.
2. Extract the entire archive. Run **PeakCut-EN.exe** for English or **PeakCut-ZH.exe** for Chinese. Keep the _internal folder beside the executables. The top-right language button preserves edits.
3. Set clip count and seconds per clip, then import a recording. Rescan replaces existing edits.
4. Double-click a row to play. Edit In and Out in seconds and click Apply. Add inserts another interval. Remove drops the selected interval.
5. Export to a new MP4 file. Clips play in chronological order. Optional 1080 × 1920 center cropping can cut off edge HUDs. Preview uses original framing.

## Find recurring cues

Try the bundled synthetic crown.mp4 with 3 seconds per clip. Click the chart near 3.5 seconds or open Match HUD, enter 3.5 and click Go. Drag around the crown on its dark panel and click Match and replace clips. Expect two clips covering seconds 3 and 12. A successful match replaces the list. No matches keeps your edits.

![Selecting the crown](hud-en.png)

The matcher samples five grayscale frames per second and measures normalized correlation in a fixed rectangle. Scores of 0.80 or higher count as matches. The percentage measures similarity, not probability. Moving, brief or animated cues may be missed. The tool does not understand game rules or read text.

## How the ranking works

FFmpeg decodes four small grayscale frames per second. Every half second the app measures changes across the full frame and center, the fraction of strongly changed pixels, contrast, audio level and rising volume. NumPy fits up to six K-means clusters per recording. Uncommon clusters boost a weighted activity score. A short smoothing pass reduces isolated spikes. The highest scoring non-overlapping windows win, with roughly 65% of each window reserved for context before the peak.

The chart displays relative activity, not confidence. This experimental detector has no game-specific knowledge. Camera spins, menus, music and commentary can outrank quiet tactical plays. Only the first video and first audio track are used. Silent video works. Manual intervals can overlap and repeat footage. Export uses temporary disk space for H.264 and uncompressed audio. Long recordings require a full decode and memory for a 2 kHz mono track.


## Source build

Use Python 3.12 with Tk. Run `python -m pip install -r requirements.txt` and `python studio.py --en` or `python studio.py --zh`. Run `python -m unittest -v` for synthetic pipeline tests. Use `python -m pip install pyinstaller` and `python -m PyInstaller --windowed --onedir --name PeakCut studio.py` to package. Copies of the executable ending in -EN or -ZH select their respective languages. FFmpeg remains external.
## PeakCut Skill

Copy peakcut into ~/.codex/skills/ and start a fresh session. Try “$peakcut Cut this gameplay recording into three 10-second highlights and export MP4.” Requires uv, FFmpeg and FFprobe. The first run may download Python or NumPy.

The script works locally by default. Host AI review may expose frames to the host service. Optional BYOK mode requires PEAKCUT_API_URL (full HTTPS Chat Completions endpoint), PEAKCUT_MODEL (vision capable) and PEAKCUT_API_KEY injected locally via your secret manager. Restart the host to inherit these variables. Keep keys out of chat and Git. Explicitly authorize vision review to send the goal and up to 20 grayscale strips, possibly including player names or chat. Provider fees may apply. No audio or full video is sent by the script.
