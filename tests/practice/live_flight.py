"""Run an isolated Windows free-flight DVR check on an imported Kiln project."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import tempfile
import time
import uuid


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = Path(__file__).with_name("LiveFlight.gd")
ENGINE = "Godot_v4.8-stable_win64.exe"
INPUTS = ("project.godot", "Main.tscn", "Main.gd", ".godot/extension_list.cfg",
          "kiln.gdextension", "bin/kiln.dll", "bin/bf_flight.dll", "Estuary.site",
          "Estuary-light.site", "lines/HarbourRun.gd", "lines/EstuaryCircuit.gd",
          "lines/StickTape.gd", "practice/Recording.gd", "practice/Practice.gd",
          "practice/Retry.gd", "practice/Ghost.gd")


def check(condition, detail):
    if not condition:
        raise RuntimeError(detail)


def local(path):
    check(path.is_absolute() and not str(path).startswith("\\\\"), "Use an absolute local path")
    path = path.resolve(strict=True)
    check(not str(path).startswith("\\\\") and not path.is_relative_to(ROOT) and "work" in path.parts,
          "Use a local work directory outside the checkout")
    return path


def ignore(directory, names):
    skipped = {"editor", "shader_cache", "exported", ".git"}
    for name in set(names) - skipped:
        attrs = (Path(directory) / name).lstat().st_file_attributes
        check(not attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT, "Unexpected link in the expanded project")
    return skipped


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1 << 20), b""):
            result.update(block)
    return result.hexdigest()


def stage(base, project):
    check(base.name == "work" and base.is_dir() and not base.is_relative_to(project),
          "Expected WORK and a separate expanded project")
    check(all((project / name).is_file() for name in INPUTS), "Incomplete expanded project")
    engine = local(base / "engine" / ENGINE)
    check(engine.is_file() and engine.parent == base / "engine", "Expected a local Godot 4.8 binary")
    folder = Path(tempfile.mkdtemp(dir=base, prefix="l"))
    print("Disposable live flight in", folder, flush=True)
    shutil.copytree(project, folder / "s", ignore=ignore)
    # A private engine directory also excludes neighboring portable-mode flags.
    shutil.copyfile(engine, folder / ENGINE)
    shutil.copyfile(SCRIPT, folder / SCRIPT.name)
    inputs = {name: digest(folder / "s" / name) for name in INPUTS}
    inputs[ENGINE] = digest(folder / ENGINE)
    inputs[SCRIPT.name] = digest(folder / SCRIPT.name)
    return folder, inputs


def launch(folder, token, case, rendered):
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("KILN_", "GODOT_", "PYTHON"))}
    for key, leaf in (("APPDATA", "roaming"), ("LOCALAPPDATA", "local"),
                      ("TEMP", "temp"), ("TMP", "temp"), ("USERPROFILE", "u"), ("HOME", "u")):
        target = folder / leaf
        target.mkdir(exist_ok=True)
        env[key] = str(target)
    env.update(KILN_SHOTS=str(folder), KILN_LIVE_TOKEN=token, GODOT_SILENCE_ROOT_WARNING="1")
    env["PATH"] = os.environ["SystemRoot"] + "\\System32;" + os.environ["SystemRoot"]
    mode = "rendered" if rendered else "headless"
    with (folder / "permit").open("x", encoding="ascii") as permit:
        permit.write(f"{token} {case} {mode}")
    cmd = [folder / ENGINE, "--path", folder / "s", "--script", folder / SCRIPT.name,
           "--log-file", folder / "engine.log"]
    flags = subprocess.CREATE_NO_WINDOW
    if rendered:
        cmd += ["--windowed", "--resolution", "1920x1080", "--position", "-1910,120",
                "--disable-vsync", "--audio-driver", "WASAPI"]
    else:
        cmd += ["--headless", "--audio-driver", "Dummy"]
        flags |= subprocess.BELOW_NORMAL_PRIORITY_CLASS
    info = subprocess.STARTUPINFO()
    info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    info.wShowWindow = subprocess.SW_HIDE
    # Launch the actual process, avoiding a surviving child on timeout.
    with (folder / "stdout.log").open("xb") as log:
        started = time.monotonic()
        process = subprocess.Popen(cmd + ["--", case, mode], cwd=folder, env=env, startupinfo=info,
                                   stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                   creationflags=flags)
        try:
            status = process.wait(timeout=270 if rendered else 100)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=10)
    elapsed = time.monotonic() - started
    check(status == 0, f"Godot returned {status}. See {folder / 'engine.log'}")
    check(not (folder / "permit").exists(), "Runner did not consume the one-use profile permit")
    return elapsed


def verify_log(folder, token, rendered):
    body = (folder / "engine.log").read_text("utf8", errors="replace")
    stdout = (folder / "stdout.log").read_text("utf8", errors="replace")
    for text in (body, stdout):
        check(not re.search(r"ERROR:|WARNING:|KILN_LIVE_FAIL|KILN_PROFILE_BLOCKED|KILN_QA_PROFILE_REQUIRED",
                            text), "Engine diagnostic in the run logs")
    lines = body.splitlines()
    check(lines and lines[0].startswith("Godot Engine v4.8.stable"), "Expected Godot 4.8 stable")
    ready = [line for line in lines if line.startswith("KILN_READY ")]
    check(len(ready) == 1 and "K5 Freestyle" in ready[0] and "Betaflight" in ready[0] and
          ready[0].replace("\\", "/").endswith((folder / "roaming/KilnFPV").as_posix()),
          "Missing virtual stock setup or incorrect profile")
    begin, passed = f"KILN_LIVE_BEGIN {token}", f"KILN_LIVE_PASS {token}"
    check([line for line in lines if line.startswith("KILN_LIVE")] == [begin, passed]
          and lines.index(begin) < lines.index(ready[0]) < lines.index(passed), "Missing run markers")
    exits = [line for line in lines if line.startswith("KILN_EXIT")]
    if rendered:
        check(len(exits) == 1 and lines.index(exits[0]) > lines.index(passed) and
              re.fullmatch(r"KILN_EXIT sync_us=\d+ queue_us=\d+ result=0", exits[0]),
              "Engine exit barrier incomplete")
    else:
        check(not exits, "Unexpected rendered exit marker")


def verify_clip(path, source, ghost):
    # Read the fixed KVR1 layout independently of Godot and Recording.gd.
    check(328 <= path.stat().st_size <= 56 + 120001 * 240 + 32, "Invalid clip size")
    data = path.read_bytes()
    check(hashlib.sha256(data[:-32]).digest() == data[-32:], "Clip checksum mismatch")
    magic, version, size, location, pad, count, first, last = struct.unpack_from("<4sHHHHIqq", data)
    check((magic, version, size, location, pad) == (b"KVR1", 1, 240, 5, 1 if ghost else 5),
          "Unexpected recording format or launch")
    check((count, first, last) == (source["retained"], source["start_tick"], source["end_tick"])
          and len(data) == 56 + count * size + 32, "Clip and live boundaries differ")
    previous, gap, armed, changes, prior = None, 0, False, 0, None
    for offset in range(56, len(data) - 32, size):
        tick, x, y, z = struct.unpack_from("<q3f", data, offset)
        sticks = struct.unpack_from("<8f", data, offset + 100)
        contacts, drops, camera_lag, control_lag, flags = struct.unpack_from("<IIHHI", data, offset + 224)
        if previous is None:
            check(tick == first, "Unexpected first saved tick")
        else:
            check(0 < tick - previous <= 20, f"Recording gap at {tick}")
            gap = max(gap, tick - previous)
        check(not (contacts or drops or camera_lag or control_lag) and flags & 2, "Invalid flight state")
        check(all(math.isfinite(v) for v in (x, y, z)) and all(abs(v) <= 1.0 for v in sticks)
              and sticks[:4] == sticks[4:], f"Invalid position or channel at {tick}")
        check(not armed or flags & 1, "Unexpected mid-flight disarm")
        armed = bool(flags & 1)
        check((tick > 300 or not armed) and (tick < 400 or armed), f"Unexpected arming at {tick}")
        changes += prior is not None and prior != sticks
        previous, prior = tick, sticks
    check(previous == last and math.dist((x, y, z), source["final_m"]) < 0.001 and changes > 20,
          "Missing endpoint or stick changes")
    return {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
            "max_gap_ms": gap, "input_changes": changes}


def statistics(intervals):
    ordered = sorted(intervals)
    count = len(ordered)
    ranks = {f"p{p}_ms": ordered[math.ceil(p * count / 100) - 1] / 1000 for p in (50, 95, 99)}
    return dict(ranks, max_ms=ordered[-1] / 1000, fps=count * 1e6 / sum(ordered),
                elapsed_s=sum(ordered) / 1e6, over_8_33=sum(us > 8330 for us in ordered),
                over_16_67=sum(us > 16670 for us in ordered), over_100=sum(us > 100000 for us in ordered),
                over_250=sum(us > 250000 for us in ordered))


def check_row(row, duration, rendered):
    frames = row["frames"]
    check(row["end_tick"] == duration and row["start_tick"] == max(0, duration - 120000)
          and (row["evicted"] > 0) == (duration > 120000)
          and row["journal_rows"] + 1 == row["evicted"] + row["retained"]
          and row["contacts"] == row["drops"] == 0 and row["distance_m"] > 220
          and row["core_us"] > 0 and row["osd_us"] > 0 and 0 < row["soc"] < 1,
          "Invalid route, journal, trim or simulation counters")
    if duration == 171500:
        check(row["min_z"] < -950 and row["max_z"] > 953 and row["distance_m"] > 3800
              and math.dist(row["final_m"], (200, 6.5, 900)) < 0.01, "Unexpected Harbour flight")
    if duration == 15000:
        check(row["delay_ms"] == 300 and frames >= row["visible"] >= row["in_frustum"] > frames / 2
              and row["max_gap_m"] > 4, "Insufficient ghost visibility")
    intervals = row.pop("interval_us")
    ends = row.pop("frame_end_tick")
    if not rendered:
        check(not intervals and not ends and frames == math.ceil(duration * 165 / 1000),
              "Unexpected headless schedule")
        return
    check(len(intervals) == len(ends) == frames and frames > 100 and row["audio_frames"] > 0
          and row["drain_us"] > 0, "Missing real-time samples")
    elapsed = 0
    for interval, end in zip(intervals, ends):
        check(type(interval) is int and interval > 0 and elapsed < duration * 1000, "Invalid frame clock")
        elapsed += interval
        check(end == min(duration, elapsed // 1000), "Wall time and physics ticks differ")
    check(ends[-1] == duration, "Missing final interval")
    row["timing"] = statistics(intervals)


def verify(folder, token, case, rendered):
    verify_log(folder, token, rendered)
    report = json.loads((folder / "trace.json").read_text("utf8"))
    ghost = case == "ghost"
    check(report["token"] == token and report["case"] == case and report["rendered"] is rendered
          and report["pad"] == ("Estuary/foundry" if ghost else "Estuary/drydock")
          and report["audio"] == ("WASAPI" if rendered else "Dummy") and report["muted"] is True
          and report["quality"] == "High" and report["limit"] == 165
          and report["resolution"] == ([1920, 1080] if rendered else []), "Invalid run identity")
    check_row(report["source"], 18000 if ghost else 171500, rendered)
    if ghost:
        check_row(report["chase"], 15000, rendered)
    slot = folder / "roaming/KilnFPV/recordings-v1/slot-01/flight.kvr"
    report["recording"] = verify_clip(slot, report["source"], ghost)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, help="Absolute local work folder with engine/")
    parser.add_argument("--project", required=True, type=Path, help="Reviewed expanded project")
    parser.add_argument("--ghost", action="store_true", help="Run the shorter Quay ghost case")
    parser.add_argument("--rendered", action="store_true",
                        help="Lead only. Use a hidden 1920 x 1080 real-time run with muted WASAPI")
    args = parser.parse_args()
    check(os.name == "nt", "Windows only")
    folder, inputs = stage(local(args.work), local(args.project))
    token = uuid.uuid4().hex
    case = "ghost" if args.ghost else "harbour"
    elapsed = launch(folder, token, case, args.rendered)
    report = verify(folder, token, case, args.rendered)
    report.update(process_seconds=elapsed, input_sha256=inputs)
    with (folder / "summary.json").open("x", encoding="utf8") as output:
        json.dump(report, output, indent=2, allow_nan=False)
    row = report["chase" if args.ghost else "source"]
    print("Live recording PASS", case, "rendered" if args.rendered else "headless")
    print("Saved", report["source"]["retained"], "samples from tick", report["source"]["start_tick"],
          "through", report["source"]["end_tick"], "in slot 1")
    print("Flight", row["end_tick"], "ms,", round(row["distance_m"], 2), "m, drops", row["drops"])
    if args.ghost:
        print("Ghost in frustum", row["in_frustum"], "of", row["frames"], "frames")
    if args.rendered:
        print("Intervals", json.dumps(row["timing"]), "skips", row["skips"], "rejected", row["rejected"])
    print("Report", folder / "summary.json")


if __name__ == "__main__":
    main()
