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


def completion(session):
    start = re.search(r"^FILM_START (.+) frames (\d+) fps 60 mix 48000 quality (\d+)$", session, re.M)
    require(start and session.count("FILM_START ") == 1 and session.count("KILN_FILM ") == 1
            and "ERROR:" not in session,
            "A complete flight capture is required.")
    n = int(start[2])
    finish = re.search(r"^KILN_FILM (\d+) frames, (\d+) stereo samples, peak ([0-9.eE+-]+) PASS$", session, re.M)
    require(finish and start.end() < finish.start() and int(finish[1]) == n
            and int(finish[2]) == n*(RATE//FPS) and 0 < float(finish[3]) < 1,
            "Invalid capture completion record")
    ended = re.findall(r"^DEMO_END \d+ (\d+) .+ 0 drops$", session[start.end():finish.start()], re.M)
    require(len(ended) == 1 and session.count("DEMO_END ") == 1 and n >= 2
            and round(int(ended[0])*FPS/1000) == n, "A complete demonstration is required")
    return start[1], n, int(start[3])


def review(folder):
    session = (folder.parent / "session.log").read_text(encoding="utf8")
    name, n, quality = completion(session)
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
    summary = dict(name=name, frames=n, time_s=n/FPS, quality=quality,
                   max_kmh=round(max_speed*3.6,1), max_distance_per_frame=round(max(strides),4),
                   largest_luma_steps=[(i,round(x,4)) for x,i in changes[:6]])
    for key in ("mean_luma","white_ratio","black_ratio","interference","peak","omega_dps"):
        series = [row[key] for row in rows]
        summary[key] = [round(min(series),5),round(max(series),5),series.index(max(series))]
    print(json.dumps(summary), flush=True)
    return summary


def sensor_frames(folder, sensor, size, count):
    from PIL import Image

    # Matched 16:9 output. Check the image on both sides of each
    # 4:3 mask edge, leaving space for JPEG block transitions.
    for i in range(count):
        with Image.open(folder / f"{i:05}.jpg") as pic:
            if size is None:
                size = pic.size
                require(size[0] >= 640 and size[0]*9 == size[1]*16, "Use 16:9 sensor captures")
            require(pic.format == "JPEG" and pic.size == size, f"Different output format or dimensions at {i}")
            pic.draft("L", (size[0]//4, size[1]//4))
            screen = pic.convert("L")
            w, h = screen.size
            edge = w//8
            for x0, x1 in [(0, edge-3), (w-edge+3, w)]:
                high = screen.crop((x0, 0, x1, h)).getextrema()[1]
                require((high <= 12) == (sensor == "sd"), f"Unexpected {sensor} side mask at {i}")
            for x0 in (edge+3, w-edge-10):
                high = screen.crop((x0, 0, x0+7, h)).getextrema()[1]
                require(high > 12, f"Dark or masked active {sensor} picture at {i}")
    return size


def compare_sensors(work, names):
    """Check a motion comparison without combining the two displays into a movie."""
    require(len(names) == 2, "Pass an HD and an SD capture in that order")
    clips = []
    for name, sensor in zip(names, ("hd", "sd")):
        folder = (work / name / "frames").resolve()
        require(folder.parent.parent == work, "Expected a direct capture directory")
        info = review(folder)
        log = (folder.parent / "session.log").read_text(encoding="utf8")
        sky = re.findall(rf"FILM_SENSOR --sensor-{sensor} sky ([0-2])\b", log)
        require(len(sky) == 1, f"Expected --sensor-{sensor}")
        with (folder / "frames.csv").open(newline="", encoding="utf8") as f:
            rows = list(csv.DictReader(f))
        clips.append((info, folder, sky, rows))
    (hd, a, sky_a, first), (sd, b, sky_b, second) = clips
    require(sky_a == sky_b and all(hd[key] == sd[key] for key in ("name", "frames", "quality")),
            "Match the flight, sky, quality and frame count")
    columns = ("tick_ms", "x", "y", "z", "speed_mps", "omega_dps", "rpm0", "rpm1", "rpm2", "rpm3")
    for i, (left, right) in enumerate(zip(first, second)):
        require(all(left[key] == right[key] for key in columns), f"Flight changed at frame {i}")
        require(float(left["interference"]) == float(right["interference"]) == 0.,
                f"Signal loss at frame {i}")
    require((a/"pilot.f32").read_bytes() == (b/"pilot.f32").read_bytes(), "Different motor audio")
    size = sensor_frames(a, "hd", None, len(first))
    sensor_frames(b, "sd", size, len(second))
    print(f"SENSOR PASS {hd['name']} sky {sky_a[0]}, {len(first)} matching frames and identical audio")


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
        elif title == "Estuary Quays":
            require(info["name"] in {"Quay circuit", "Fan sprint", "Beacon reach", "Harbour run", "North passage", "South passage"}, "Choose an Estuary guide")
            require(all(old["name"] != info["name"] for old in reviews), "Repeated Estuary guide")
        reviews.append(info)
        inputs += ["-framerate", str(FPS), "-i", location/"%05d.jpg",
                   "-f","f32le","-ar",str(RATE),"-ac","2","-i", location/"pilot.f32"]
        filters += [f"[{i*2}:v]scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1[v{i}]",
                    f"[{i*2+1}:a]afade=t=in:d=0.015,afade=t=out:st={info['time_s']-.095:.5f}:d=0.09[a{i}]"]
        labels.append(f"[v{i}][a{i}]")
    filters.append("".join(labels)+f"concat=n={len(names)}:v=1:a=1[vout][aout]")
    dest.mkdir()
    movie = dest/{"Northbank Works":"Northbank.mp4", "Freestyle":"Freestyle.mp4",
                  "First passes":"Approaches.mp4", "Violet City":"Violet.mp4",
                  "Daylight":"Daylight.mp4", "Estuary Quays":"Estuary.mp4"}[title]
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
    parser.add_argument("--ffmpeg",type=Path)
    parser.add_argument("--output",help="New local review folder under work")
    parser.add_argument("--compare-sensors",action="store_true",help="Check one HD / SD pair without encoding")
    parser.add_argument("--title",default="Northbank Works",choices=("Northbank Works","Freestyle","First passes","Violet City","Daylight","Estuary Quays"))
    args=parser.parse_args()
    path=args.work.resolve()
    require(args.work.is_absolute() and path.name=="work" and not path.is_relative_to(ROOT), "Absolute scratch work required")
    if args.compare_sensors:
        if args.ffmpeg or args.output:
            parser.error("Omit --ffmpeg and --output for sensor comparisons")
    elif not args.ffmpeg or not args.output:
        parser.error("Encoding requires --ffmpeg and --output")
    require(all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*",s) for s in args.tags + ([args.output] if args.output else [])), "Expected simple names")
    if args.compare_sensors:
        compare_sensors(path,args.tags)
    else:
        encode(args.ffmpeg.resolve(),path,args.tags,path/args.output,args.title)
