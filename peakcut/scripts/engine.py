import json
import subprocess as sp
import tempfile
from pathlib import Path
import numpy as np

FLAGS = getattr(sp, "CREATE_NO_WINDOW", 0)
FF = ["ffmpeg", "-nostdin", "-v", "error", "-xerror"]


def run(args):
    p = sp.run(args, capture_output=True, creationflags=FLAGS)
    if p.returncode:
        raise ValueError(p.stderr.decode(errors="replace")[-500:] or "FFmpeg failed")
    return p.stdout


def probe(path):
    data = json.loads(run(["ffprobe", "-v", "error", "-show_streams",
                           "-show_format", "-of", "json", path]))
    streams = data["streams"]
    video = next((s for s in streams if s["codec_type"] == "video"
                  and not s["disposition"]["attached_pic"]), None)
    if video is None:
        raise ValueError("没有视频轨道 / No video stream")
    duration = float(video.get("duration") or data["format"]["duration"])
    if not np.isfinite(duration) or duration < 1:
        raise ValueError("视频至少需要一秒 / Minimum duration 1s")
    return duration, any(s["codec_type"] == "audio" for s in streams)


def features(path, duration, audio, progress):
    # Four grayscale frames per second, aggregated in half-second windows.
    rows = []
    prev = None
    with tempfile.TemporaryFile() as err:
        with sp.Popen(FF + ["-i", path, "-map", "0:V:0", "-vf",
                           "fps=4,scale=96:54:flags=fast_bilinear,format=gray",
                           "-f", "rawvideo", "-"], stdout=sp.PIPE, stderr=err,
                      creationflags=FLAGS) as p:
            while raw := p.stdout.read(96*54):
                frame = np.frombuffer(raw, np.uint8).astype(float).reshape(54, 96)
                diff = abs(frame - (prev if prev is not None else frame))
                rows.append([diff.mean(), diff[12:42, 22:74].mean(),
                             (diff > 50).mean(), frame.std()])
                prev = frame
                if len(rows) % 40 == 0:
                    progress(min(69, int(70*len(rows)/(duration*4))))
        if p.returncode or not rows:
            err.seek(0)
            raise ValueError(err.read().decode(errors="replace")[-500:] or "Decode failed")
    x = np.array(rows[:len(rows)//2*2]).reshape(-1, 2, 4).mean(axis=1)
    progress(70)
    sound = np.zeros(len(x))
    if audio:
        # Resampling also inserts leading silence for delayed tracks.
        raw = run(FF + ["-i", path, "-map", "0:a:0", "-ac", "1", "-af",
                        "aresample=2000:async=1:first_pts=0", "-t", str(duration),
                        "-f", "s16le", "-"])
        a = np.frombuffer(raw, "<i2")[:len(x)*1000]
        a = np.pad(a, (0, len(x)*1000-len(a))).reshape(-1, 1000)
        sound = 10*np.log10(1+np.einsum("ij,ij->i", a, a, dtype=float)/1000)
    progress(92)
    return np.column_stack((x, sound, np.maximum(0, np.diff(sound, prepend=sound[0]))))


def rank(x):
    # Fit K-means to this recording. Rare states boost active moments only.
    z = np.clip((x-np.median(x, axis=0)) /
                np.maximum(x.std(0), [2, 2, .02, 4, 3, 2]), -6, 6)
    action = z.clip(0) @ [.23, .24, .12, 0, .28, .13]
    centers = z[np.argsort(action)[np.linspace(0, len(x)-1, min(6, len(x))).astype(int)]]
    for _ in range(20):
        labels = ((z[:, None]-centers)**2).sum(2).argmin(1)
        updated = np.array([z[labels == i].mean(0) for i in np.unique(labels)])
        if updated.shape == centers.shape and np.allclose(updated, centers):
            break
        centers = updated
    rarity = -np.log(np.bincount(labels)[labels]/len(x))
    score = action * (1 + .18*rarity)
    score = np.convolve(np.pad(score, 2), [.08, .2, .44, .2, .08], "valid")
    return score, z


def analyze(path, count=5, seconds=12, progress=lambda v: None):
    duration, audio = probe(path)
    score, z = rank(features(path, duration, audio, progress))
    clips = []
    length = min(seconds, duration)
    for i in np.argsort(-score):
        if score[i] < .08:
            break
        start = max(0, min(duration-length, float(i)/2+.25-length*.65))
        end = start+length
        if any(start < b and end > a for a, b, *_ in clips):
            continue
        reason = ("画面变化 / Motion", "声音突增 / Audio", "音画同步 / Both")
        m, s = max(z[i, :3]), max(z[i, 4:])
        clips.append([start, end, reason[2 if min(m,s) > .7 else int(s > m)]])
        if len(clips) == count:
            break
    progress(100)
    return duration, audio, score, sorted(clips)


def export(path, clips, output, vertical=False, progress=lambda v: None, *, mute=False, fade=0):
    duration, audio = probe(path)
    if Path(output).exists():
        raise ValueError("文件已存在，请换个名字 / File exists")
    if not clips or any(not 0 <= a < b <= duration+.001 for a,b,*_ in clips):
        raise ValueError("检查片段时间 / Invalid selection")
    vf = ("scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
          if vertical else "pad=ceil(iw/2)*2:ceil(ih/2)*2")
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        parts = []
        for i, (a,b,*_) in enumerate(sorted(clips)):
            name = f"{i}.mkv"
            args = FF + ["-ss", str(a), "-i", path, "-t", str(b-a), "-map", "0:V:0"]
            filters = vf
            sound = "aresample=48000:async=1:first_pts=0,apad"
            if fade:
                length = min(fade,(b-a)/2)
                for direction,start in [("in",0),("out",b-a-length)]:
                    option = f"fade=t={direction}:st={start}:d={length}"
                    filters += ","+option
                    sound += ",a"+option
            if audio and not mute:
                args += ["-map", "0:a:0", "-af", sound,
                         "-ac", "2", "-c:a", "pcm_s16le"]
            run(args + ["-vf", filters, "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", "19", "-pix_fmt", "yuv420p", root/name])
            parts.append(f"file '{name}'")
            progress(int(95*(i+1)/len(clips)))
        (root/"list.txt").write_text("\n".join(parts), encoding="ascii")
        run(FF + ["-n", "-f", "concat", "-i", root/"list.txt", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                  "-movflags", "+faststart", output])
    progress(100)



HUD_SCALE = "scale=768:432:flags=bilinear,format=gray"


def snapshot(path, time):
    raw = run(FF + ["-ss", str(time), "-i", path, "-map", "0:V:0",
                    "-frames:v", "1", "-vf", HUD_SCALE, "-f", "rawvideo", "-"])
    if len(raw) != 768*432:
        raise ValueError("没有画面，请稍往前选 / Choose an earlier frame")
    return np.frombuffer(raw, np.uint8).reshape(432, 768)


def find_events(path, frame, box, seconds, count, progress=lambda v: None):
    duration, audio = probe(path)
    x, y, right, bottom = box
    w, h = right-x, bottom-y
    if not (0 <= x < right <= 768 and 0 <= y < bottom <= 432 and min(w,h) >= 8):
        raise ValueError("框选区域太小 / Select at least 8 × 8 pixels")
    ref = frame[y:bottom, x:right].astype(np.float32).ravel()
    ref -= ref.mean()
    if ref.std() < 8:
        raise ValueError("请框选对比明显的图标 / Select a higher contrast icon")
    ref /= np.sqrt(np.sum(ref*ref))
    scores = []
    vf = f"fps=5,{HUD_SCALE},crop={w}:{h}:{x}:{y}"
    with tempfile.TemporaryFile() as err:
        with sp.Popen(FF + ["-i", path, "-map", "0:V:0", "-vf", vf,
                           "-f", "rawvideo", "-"], stdout=sp.PIPE, stderr=err,
                      creationflags=FLAGS) as p:
            while raw := p.stdout.read(w*h):
                a = np.frombuffer(raw, np.uint8).astype(np.float32)
                a -= a.mean()
                scores.append(float(np.sum(a*ref)/max(1, np.sqrt(np.sum(a*a))))
                              if a.std() >= 5 else 0.)
                if len(scores) % 30 == 0:
                    progress(min(99, int(20*len(scores)/duration)))
        if p.returncode or not scores:
            err.seek(0)
            raise ValueError(err.read().decode(errors="replace")[-500:] or "Decode failed")
    scores = np.clip(scores, 0, 1)
    hits = np.flatnonzero(scores >= .80)
    groups = np.split(hits, np.flatnonzero(np.diff(hits) > 4)+1)
    length = min(seconds, duration)
    clips = []
    for group in sorted((g for g in groups if len(g)), key=lambda g: -scores[g].max()):
        onset = float(group[0])/5+.1
        start = max(0., min(duration-length, onset-length*.65))
        end = start+length
        if all(end <= a or start >= b for a,b,_ in clips):
            clips.append([start, end, f"图案匹配 / HUD  {scores[group].max():.0%}"])
            if len(clips) == count:
                break
    progress(100)
    return duration, audio, scores, sorted(clips)
