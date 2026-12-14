# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy>=2,<3"]
# ///
"""Local video editing. Without --out, print the proposed timeline only."""
import argparse
import json

import re
import subprocess

from pathlib import Path

import engine


def seconds(value):
    parts = value.split(":")
    if len(parts) > 3 or not re.fullmatch(r"(?:\d+:){0,2}\d+(?:\.\d+)?", value):
        raise ValueError(f"Invalid timestamp: {value}")
    result = 0
    for index, part in enumerate(parts):
        if index and float(part) >= 60:
            raise ValueError(f"Invalid timestamp: {value}")
        result = result*60+float(part)
    return result


def merge(intervals):
    result = []
    for a,b in sorted(intervals):
        if b <= a:
            continue
        if result and a <= result[-1][1]:
            result[-1][1] = max(result[-1][1], b)
        else:
            result.append([a,b])
    return result


def audible(path, duration, db, gap, pad):
    args = ["ffmpeg","-nostdin","-nostats","-hide_banner","-xerror","-i",path,
            "-map","0:a:0","-af",f"aresample=16000:async=1:first_pts=0,apad,atrim=duration={duration},silencedetect=n={db}dB:d={gap}",
            "-t",str(duration),"-f","null","-"]
    proc = subprocess.run(args,capture_output=True,creationflags=engine.FLAGS)
    log = proc.stderr.decode(errors="replace")
    if proc.returncode:
        raise ValueError(log[-500:])
    start = 0.
    windows = []
    for kind,value in re.findall(r"\[(?:Parsed_)?silencedetect[^\]]*\] silence_(start|end): ([\d.eE+-]+)",log):
        t = min(duration,max(0.,float(value)))
        if kind=="start":
            if t > start+.01:
                windows.append([max(0.,start-pad),min(duration,t+pad)])
            start = duration
        else:
            start = t
    if duration > start+.01:
        windows.append([max(0.,start-pad),duration])
    return merge(windows)


def matches(srt, keyword, duration, before, after):
    blocks = re.split(r"\n\s*\n",srt.read_text(encoding="utf-8-sig").strip())
    hits = []
    for block in blocks:
        match = re.search(r"(\d+:\d+:\d+[,.]\d+)\s*-->\s*(\d+:\d+:\d+[,.]\d+)",block)
        if match and keyword.casefold() in block[match.end():].casefold():
            a,b = [seconds(t.replace(",",".")) for t in match.groups()]
            hits.append([max(0,a-before),min(duration,b+after)])
    return merge(hits)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("--keep",nargs=2,action="append",metavar=("START","END"))
    p.add_argument("--remove-silence",action="store_true")
    p.add_argument("--db",type=float,default=-35)
    p.add_argument("--gap",type=float,default=.8)
    p.add_argument("--pad",type=float,default=.18)
    p.add_argument("--srt",type=Path)
    p.add_argument("--keyword")
    p.add_argument("--before",type=float,default=5)
    p.add_argument("--after",type=float,default=3)
    p.add_argument("--vertical",action="store_true")
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    src=args.source.resolve(strict=True)
    duration,audio=engine.probe(src)
    if args.out and (args.out.exists() or args.out.suffix.lower()!=".mp4"):
        p.error("Choose a new .mp4 file")
    if not (-100<=args.db<=0 and .05<=args.gap<=600 and
            all(0<=v<=3600 for v in (args.pad,args.before,args.after))):
        p.error("Invalid threshold or padding")
    if bool(args.srt)!=bool(args.keyword):
        p.error("Use --srt and --keyword together")
    clips=[[0,duration]]
    if args.keep:
        clips=[[seconds(a),seconds(b)] for a,b in args.keep]
        if any(not 0<=a<b<=duration+.001 for a,b in clips):
            p.error("Interval outside video or reversed")
        clips=merge(clips)
    if args.srt:
        hits=matches(args.srt,args.keyword,duration,args.before,args.after)
        clips=merge((max(a,c),min(b,d)) for a,b in clips for c,d in hits)
    if args.remove_silence:
        if not audio:
            p.error("No audio track")
        sound=audible(src,duration,args.db,args.gap,args.pad)
        clips=merge((max(a,c),min(b,d)) for a,b in clips for c,d in sound)
    output=None
    if args.out and clips:
        engine.export(src,clips,args.out.resolve(),args.vertical)
        output=str(args.out.resolve())
    print(json.dumps(dict(intervals=clips,seconds=round(sum(b-a for a,b in clips),3),output=output)))


if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError) as exc:
        raise SystemExit(str(exc)) from None

