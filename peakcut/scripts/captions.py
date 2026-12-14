# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["faster-whisper>=1.1,<2"]
# ///
"""Transcribe locally to UTF-8 SRT. Optional MP4 soft subtitles."""
import argparse
import json
from pathlib import Path
import subprocess
import numpy as np
import tempfile
from faster_whisper import WhisperModel


def stamp(t):
    seconds,ms=divmod(round(t*1000),1000)
    minutes,s=divmod(seconds,60)
    h,m=divmod(minutes,60)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--model",default="tiny",help="Multilingual model name or local folder")
    p.add_argument("--offline",action="store_true")
    p.add_argument("--language",help="Optional language code, e.g. en or zh")
    p.add_argument("--prompt",help="Optional vocabulary hint for names and game terms")
    p.add_argument("--mux",type=Path,help="Also add a selectable subtitle track to a new MP4")
    args=p.parse_args()
    source=args.source.resolve(strict=True)
    if args.out.exists() or args.out.suffix.lower()!=".srt":
        p.error("Choose a new .srt file")
    if args.mux and (args.mux.exists() or args.mux.suffix.lower()!=".mp4"):
        p.error("Choose a new MP4 file")
    model=WhisperModel(args.model,device="cpu",compute_type="int8",local_files_only=args.offline)
    audio_file=tempfile.TemporaryFile()
    subprocess.run(["ffmpeg","-nostdin","-v","error","-i",source,"-map","0:a:0","-ac","1",
                    "-af","aresample=16000:async=1:first_pts=0","-f","f32le","-"],
                   stdout=audio_file,check=True)
    if not audio_file.tell():
        raise SystemExit("Empty audio track")
    audio=np.memmap(audio_file,mode="r",dtype="<f4")
    segments,info=model.transcribe(audio,language=args.language,vad_filter=True,
                                   initial_prompt=args.prompt,condition_on_previous_text=False,beam_size=3)
    cues=[]
    for segment in segments:
        text=segment.text.strip()
        if text and segment.end>segment.start:
            cues.append(f"{len(cues)+1}\n{stamp(segment.start)} --> {stamp(segment.end)}\n{text}\n\n")
    if cues:
        with args.out.open("x",encoding="utf-8") as f:
            f.writelines(cues)
        if args.mux:
            subprocess.run(["ffmpeg","-nostdin","-n","-v","error","-i",source,"-i",args.out.resolve(),
                            "-map","0:V:0","-map","0:a:0","-map","1:s:0","-c","copy","-c:s","mov_text",
                            "-disposition:s:0","default",args.mux.resolve()],check=True)
    print(json.dumps(dict(language=info.language,cues=len(cues),
                          srt=str(args.out.resolve()) if cues else None,
                          video=str(args.mux.resolve()) if args.mux and cues else None)))


if __name__=="__main__":
    main()

