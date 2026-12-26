"""Validate and encode real in-engine --film captures for local pilot review.

Run tools/run.py with --film in a new test profile for each line, then use
python -B tools/film.py WORK clip01 clip02 --ffmpeg PATH --output local-review
Each input is a tag directly inside the current local work folder. This tool
doesn't run an editor, synthesize flight poses or contact a network service.
"""
from __future__ import annotations
import argparse
import csv
import json
import math
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
FPS = 60
RATE = 48000


def require(ok, why):
    if not ok:
        raise ValueError(why)


def review(folder):
    session = (folder.parent / "session.log").read_text(encoding="utf8")
    start = re.search(r"FILM_START (.+) frames (\d+) fps 60 mix 48000 quality (\d+)", session)
    require(start and "KILN_FILM" in session and "PASS" in session and "ERROR:" not in session,
            "A complete flight capture is required.")
    n = int(start[2])
    with (folder / "frames.csv").open(newline="", encoding="utf8") as f:
        rows = [{k:float(v) for k, v in row.items()} for row in csv.DictReader(f)]
    require(len(rows) == n == len(list(folder.glob("*.jpg"))) and n >= 2, "Frame count mismatch")
    require((folder / "pilot.f32").stat().st_size == n*(RATE//FPS)*8, "Audio length mismatch")
    for i, row in enumerate(rows):
        require(all(math.isfinite(x) for x in row.values()), f"Nonfinite telemetry {i}")
        require(row["frame"] == i and row["tick_ms"] == round(1000*i/FPS), f"Timing mismatch {i}")
        require(0 < row["mean_luma"] < 1 and 0 <= row["peak"] < 1, f"Blank image or clipping {i}")
        require((folder / f"{i:05}.jpg").stat().st_size > 1000, f"Missing image {i}")
    changes = sorted(((abs(r["mean_luma"]-rows[i-1]["mean_luma"]),i)
                      for i,r in enumerate(rows) if i), reverse=True)
    strides = [math.dist([a[k] for k in "xyz"],[b[k] for k in "xyz"]) for a,b in zip(rows, rows[1:])]
    max_speed = max(row["speed_mps"] for row in rows)
    require(max(strides) <= max_speed*.017+.02, "Unexplained pose discontinuity")
    summary = dict(name=start[1], frames=n, time_s=n/FPS, quality=int(start[3]),
                   max_kmh=round(max_speed*3.6,1), max_distance_per_frame=round(max(strides),4),
                   largest_luma_steps=[(i,round(x,4)) for x,i in changes[:6]])
    for key in ("mean_luma","white_ratio","black_ratio","interference","peak","omega_dps"):
        series = [row[key] for row in rows]
        summary[key] = [round(min(series),5),round(max(series),5),series.index(max(series))]
    print(json.dumps(summary), flush=True)
    return summary


def encode(ffmpeg, work, names, dest, title="Northbank Works"):
    require(ffmpeg.is_file() and not dest.exists(), "Pass an FFmpeg executable and unused name")
    inputs, filters, labels, reviews = [], [], [], []
    for i, name in enumerate(names):
        location = (work / name / "frames").resolve()
        require(location.parent.parent == work, "Expected a direct capture directory")
        info = review(location)
        if title == "Violet City":
            require(info["name"] in {"Prism pass", "Neon chute"}, "Choose a Violet City line")
            require(all(old["name"] != info["name"] for old in reviews), "Repeated Violet City line")
        reviews.append(info)
        inputs += ["-framerate", str(FPS), "-i", location/"%05d.jpg",
                   "-f","f32le","-ar",str(RATE),"-ac","2","-i", location/"pilot.f32"]
        filters += [f"[{i*2}:v]scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1[v{i}]",
                    f"[{i*2+1}:a]afade=t=in:d=0.015,afade=t=out:st={info['time_s']-.095:.5f}:d=0.09[a{i}]"]
        labels.append(f"[v{i}][a{i}]")
    filters.append("".join(labels)+f"concat=n={len(names)}:v=1:a=1[vout][aout]")
    dest.mkdir()
    movie = dest/{"Northbank Works":"Northbank.mp4", "Freestyle":"Freestyle.mp4",
                  "First passes":"Approaches.mp4", "Violet City":"Violet.mp4"}[title]
    base = [ffmpeg, "-nostdin","-hide_banner","-loglevel","error","-xerror","-n"]
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    env = dict(os.environ,TEMP=str(work),TMP=str(work))
    def run(cmd, **kwargs):
        return subprocess.run([*base, *cmd], check=True, cwd=dest, env=env,
                              creationflags=flags, timeout=900, **kwargs)
    run([*inputs, "-filter_complex",";".join(filters), "-map","[vout]", "-map","[aout]",
         "-fps_mode","cfr","-c:v","libx264","-threads","5","-preset","fast","-crf","16",
         "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
         "-c:a","aac","-b:a","192k","-movflags","+faststart",
         "-metadata",f"title=Kiln FPV | {title}",movie])
    expected = sum(r["frames"] for r in reviews)
    progress = run(["-i",movie,"-map","0:v","-progress","pipe:1","-f","null","-"],
                   capture_output=True,text=True).stdout
    count = int(re.findall(r"^frame=(\d+)",progress,re.M)[-1])
    require(count == expected, "Decoded frame count mismatch")
    pcm = run(["-i",movie,"-map","0:a","-f","f32le","-ar",str(RATE),"-ac","2","pipe:1"],
              capture_output=True).stdout
    require(abs(len(pcm)//8-count*(RATE//FPS)) < 1024, "Decoded audio timing mismatch")
    (dest/"review.json").write_text(json.dumps(reviews, indent=2)+"\n", encoding="utf8")
    print(f"DECODE PASS {count} frames, {count/FPS:g} s, {len(pcm)//8} stereo sample pairs, {movie.stat().st_size} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work",type=Path)
    parser.add_argument("tags",nargs="+")
    parser.add_argument("--ffmpeg",required=True,type=Path)
    parser.add_argument("--output",required=True,help="New local review folder under work")
    parser.add_argument("--title",default="Northbank Works",choices=("Northbank Works","Freestyle","First passes","Violet City"))
    args=parser.parse_args()
    path=args.work.resolve()
    require(args.work.is_absolute() and path.name=="work" and not path.is_relative_to(ROOT), "Absolute scratch work required")
    require(all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*",s) for s in [args.output,*args.tags]), "Expected simple names")
    encode(args.ffmpeg.resolve(),path,args.tags,path/args.output,args.title)
