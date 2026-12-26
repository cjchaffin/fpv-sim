"""Survey packaged Kiln benchmarks on Windows x64, or compare two surveys offline."""
import argparse
from bisect import bisect_left
import csv
import ctypes as ct
from ctypes import wintypes as wt
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "tests/flight"))
import bench_report as bench

PERIOD_MS = 50
MEMORY = ("elapsed_us", "working_set_bytes", "private_bytes", "peak_working_set_bytes")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


class Counters(ct.Structure):
    # PROCESS_MEMORY_COUNTERS_EX, including PrivateUsage after PeakPagefileUsage.
    _fields_ = [("cb", wt.DWORD), ("faults", wt.DWORD), ("peak", ct.c_size_t),
                ("working", ct.c_size_t), ("quota_and_commit", ct.c_size_t * 6),
                ("private", ct.c_size_t)]


class Members(ct.Structure):
    _fields_ = [("assigned", wt.DWORD), ("count", wt.DWORD), ("pids", ct.c_size_t * 32)]


class Job:
    """Only observe descendants of one suspended-at-entry Python runner."""
    def __init__(self):
        require(os.name == "nt" and ct.sizeof(ct.c_void_p) == 8, "run requires Windows x64 Python")
        kernel = ct.WinDLL("kernel32", use_last_error=True)
        handle, dword, ptr = wt.HANDLE, wt.DWORD, ct.c_void_p

        def api(name, result, *args):
            fn = getattr(kernel, name)
            fn.restype, fn.argtypes = result, args
            return fn

        self.close = api("CloseHandle", wt.BOOL, handle)
        self.open = api("OpenProcess", handle, dword, wt.BOOL, dword)
        self.assign = api("AssignProcessToJobObject", wt.BOOL, handle, handle)
        self.query = api("QueryInformationJobObject", wt.BOOL, handle, dword, ptr, dword, ptr)
        self.image = api("QueryFullProcessImageNameW", wt.BOOL, handle, dword, wt.LPWSTR, ptr)
        self.times = api("GetProcessTimes", wt.BOOL, handle, ptr, ptr, ptr, ptr)
        self.memory = api("K32GetProcessMemoryInfo", wt.BOOL, handle, ptr, dword)
        self.wait = api("WaitForSingleObject", dword, handle, dword)
        self.stop = api("TerminateJobObject", wt.BOOL, handle, wt.UINT)
        self.handle = api("CreateJobObjectW", handle, ptr, wt.LPCWSTR)(None, None)
        if not self.handle:
            raise ct.WinError(ct.get_last_error())
        self.game = None

    def attach(self, pid):
        runner = self.open(0x0101, False, pid)  # SET_QUOTA | TERMINATE for assignment
        if not runner:
            raise ct.WinError(ct.get_last_error())
        try:
            if not self.assign(self.handle, runner):
                raise ct.WinError(ct.get_last_error())
        finally:
            self.close(runner)

    def find(self, runner, exe):
        members = Members()
        if not self.query(self.handle, 3, ct.byref(members), ct.sizeof(members), None):
            raise ct.WinError(ct.get_last_error())
        for pid in members.pids[:members.count]:
            if pid == runner:
                continue
            handle = self.open(0x100410, False, pid)  # WAIT | QUERY_INFORMATION | VM_READ
            if not handle:
                continue
            try:
                path = ct.create_unicode_buffer(32768)
                size = wt.DWORD(len(path))
                if not self.image(handle, 0, path, ct.byref(size)) or not exe.samefile(path.value):
                    continue
                fields = [ct.c_ulonglong() for _ in range(4)]
                if not self.times(handle, *(ct.byref(t) for t in fields)):
                    raise ct.WinError(ct.get_last_error())
                created = (fields[0].value - 116444736000000000) * 100  # FILETIME to Unix ns
                self.origin = time.monotonic_ns() - (time.time_ns() - created)
                self.game = handle
                return
            finally:
                if self.game != handle:
                    self.close(handle)

    def _read_counters(self):
        counters = Counters(cb=ct.sizeof(Counters))
        if self.wait(self.game, 0) == 0:
            return None
        if not self.memory(self.game, ct.byref(counters), counters.cb):
            if self.wait(self.game, 0) == 0:
                return None
            raise ct.WinError(ct.get_last_error())
        us = max(0, (time.monotonic_ns() - self.origin) // 1000)
        return us, counters.working, counters.private, counters.peak

    def sample(self):
        # During fast loading the current count can briefly exceed the
        # high-water mark in the same OS read. Reread the entire tuple.
        # Never clamp a measurement, mix timestamps or loosen the audit.
        for attempt in range(3):
            result = self._read_counters()
            if result is None or result[1] <= result[3] or attempt == 2:
                return result
            print(f"Resampling memory at {result[0]} us: "
                  f"working set {result[1]} exceeds OS peak {result[3]}", flush=True)

    def finish(self):
        if self.game:
            self.close(self.game)
        self.stop(self.handle, 1)
        self.close(self.handle)


# Block before importing run.py so its game cannot escape observation on fast launches.
GATE = """import runpy, sys
from pathlib import Path
if sys.stdin.buffer.read(1) != b'+': sys.exit(2)
sys.argv = sys.argv[1:]
sys.path.insert(0, str(Path(sys.argv[0]).parent))
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def monitor(command, exe, work, log, env, seconds):
    samples = []
    with log.open("xb") as output:
        job = Job()
        proc = None
        try:
            proc = subprocess.Popen([sys.executable, "-I", "-B", "-X", "utf8", "-c", GATE, *command],
                                    cwd=work, env=env, creationflags=subprocess.CREATE_NO_WINDOW,
                                    stdin=subprocess.PIPE, stdout=output, stderr=subprocess.STDOUT)
            job.attach(proc.pid)
            proc.stdin.write(b"+")
            proc.stdin.close()
            deadline = time.monotonic() + seconds + 10
            while proc.poll() is None:
                if time.monotonic() > deadline:
                    raise TimeoutError("runner timeout")
                delay = .01
                if not job.game:
                    job.find(proc.pid, exe)
                    next_sample = time.monotonic()
                if job.game:
                    row = job.sample()
                    if row:
                        samples.append(row)
                    # Windows may round waits upward. Keep a fixed schedule without
                    # polling tightly or backfilling a missed sample after a stall.
                    next_sample += PERIOD_MS / 1000
                    now = time.monotonic()
                    if next_sample <= now:
                        next_sample = now + PERIOD_MS / 1000
                    delay = next_sample - now
                try:
                    proc.wait(timeout=delay)
                except subprocess.TimeoutExpired:
                    pass
            return proc.returncode, samples
        finally:
            job.finish()
            if proc:
                if proc.poll() is None:
                    proc.kill()
                proc.wait(timeout=5)
                proc.stdin.close()


def read_json(path):
    def invalid(_):
        raise ValueError("non-finite number in report")
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=bench.unique,
                      parse_constant=invalid)


def peaks(samples):
    if not samples:
        return None
    result = {"samples": len(samples)}
    for index, name in ((1, "working_set"), (2, "private")):
        row = max(samples, key=lambda s: s[index])
        result[name + "_bytes"] = row[index]
        result[name + "_at_ms"] = row[0] / 1000
    return result


def sky_for(location, choice="sun"):
    # Pre-0.6 reports only have the original daylight setting or a fixed night.
    return "night" if location == "Violet" else choice


def summarize(data, samples, exit_code):
    info = bench.audit(data, data)
    issues = list(info["warnings"])
    if exit_code:
        issues.append("runner failed")
    if info["failed_checks"]:
        issues.append("game checks failed")
    require(len(samples) > 1, "no usable game memory trace")
    last = -1
    for stamp, working, private, peak in samples:
        require(stamp > last and 0 < working <= peak and private > 0, "invalid memory sample")
        last = stamp
    process = peaks(samples)
    process["os_peak_working_set_bytes"] = max(s[3] for s in samples)
    process["first_ms"] = samples[0][0] / 1000
    process["last_ms"] = last / 1000
    process["max_gap_ms"] = max(b[0]-a[0] for a, b in zip(samples, samples[1:])) / 1000
    # Align engine ticks to process creation. The engine clock starts during initialization.
    # Do not infer missing clocks from buffered log arrival times.
    def timestamp(obj, key):
        if key not in obj:
            return None
        value = obj[key]
        require(type(value) is int and 0 < value <= last, "invalid " + key)
        return value

    load = timestamp(data, "bench_us")
    current = bench.release(info["version"]) >= (0, 8)
    if current and load is None:
        issues.append("missing bench_us")
    startup = None if load is None else peaks([s for s in samples if s[0] < load])
    if load is not None and startup is None:
        issues.append("startup not sampled")
    routes, steady = {}, []
    previous = load or 0
    for raw in data["runs"]:
        name = raw["route"]
        row = info["routes"][name]
        # Preserve all --strict outcomes, including warmup, clamp and skip checks.
        for group in ("mismatch", "missing", "warnings"):
            issues.extend(f"{name} {group}: {item}" for item in row[group])
        frames = raw["frame_us"]
        begin = timestamp(raw, "sample_begin_us")
        if current and begin is None:
            issues.append(name + " missing sample_begin_us")
        readings = []
        if begin is not None:
            end = begin + sum(frames)
            require(begin >= previous and end <= last + 1_000_000, "invalid sample window")
            readings = [s for s in samples if begin <= s[0] < end]
            if not readings:
                issues.append(name + " not sampled")
            previous = end
            steady.extend(readings)
        line = {k: row[k] for k in ("ticks", "start_tick", "frames", "fps", "sample_ms", "p99_ms",
                                    "max_ms", *bench.PUBLISHED, "contacts", "sim_drops", "skips",
                                    "clamped_us", "max_tick", "final_m") if k in row}
        line["max_at_ms"] = sum(frames[:frames.index(max(frames))+1]) / 1000
        line["sample_begin_ms"] = None if begin is None else begin / 1000
        line["memory"] = peaks(readings)
        if "segments" in row:
            # Same non-overlapping windows as the frame groups. No interpolation.
            offsets = [s[0] - begin for s in readings]
            index = 0
            line["segments"] = []
            for part in row["segments"]:
                stop = bisect_left(offsets, part["end_offset_us"], lo=index)
                line["segments"].append(dict(part, memory=peaks(readings[index:stop])))
                index = stop
        routes[name] = line

    hardware = [data.get(k) for k in ("cpu", "gpu", "audio")]
    require(all(isinstance(x, str) and x.strip() for x in hardware), "missing benchmark device settings")
    for field in ("seed", "triangles"):
        value = data.get(field)
        require(type(value) in (float, int) and math.isfinite(value) and value == int(value),
                "missing map settings")
    result = {k: info[k] for k in ("version", "resolution", "quality", "cap", "location")}
    result["sky"] = bench.lighting(data, result["location"], result["version"])
    result.update(seed=data["seed"], triangles=data["triangles"], issues=issues,
                  device_key=hashlib.sha256(json.dumps(hardware).encode()).hexdigest(),
                  load_ms=None if load is None else load / 1000, process=process, startup=startup,
                  steady=peaks(steady) if all(r["memory"] for r in routes.values()) else None,
                  routes=routes)
    return result


def command(args, work, site, user):
    cmd = [ROOT/"tools/run.py", work, site, "--exe", args.exe, "--user", user,
           "--clean-path", "--real-audio", "--seconds", str(args.seconds), "--size", args.size,
           "--", "--benchmark", "--location=" + site]
    if args.quality != "high":
        cmd.append("--" + args.quality)
    if args.sky != "sun":
        cmd.append("--sky=" + args.sky)
    if args.uncapped:
        cmd.append("--uncapped")
    return cmd


def environment(work, user):
    home = work / user
    home.mkdir()
    (home/"roaming").mkdir()
    (home/"local").mkdir()
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith(("KILN_", "GODOT_", "PYTHON"))}
    env.update(HOME=str(home), USERPROFILE=str(home), HOMEDRIVE=home.drive,
               HOMEPATH=str(home)[len(home.drive):], APPDATA=str(home/"roaming"),
               LOCALAPPDATA=str(home/"local"), TEMP=str(work), TMP=str(work))
    return env


def run(args):
    require(args.work.is_absolute() and not args.work.drive.startswith("\\")
            and not args.exe.drive.startswith("\\"), "use local work and executable paths")
    base = args.work.resolve()
    args.exe = args.exe.resolve(strict=True)
    require(base.name == "work" and not base.is_relative_to(ROOT) and not base.drive.startswith("\\"),
            "use an external local work directory")
    require(args.exe.suffix.lower() == ".exe" and args.exe.is_file() and not args.exe.drive.startswith("\\"),
            "expected a local staged or installed executable")
    require(re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]*", args.tag), "use a fresh alphanumeric tag")
    require(re.fullmatch("[1-9][0-9]{1,4}x[1-9][0-9]{1,4}", args.size) and 0 < args.seconds <= 3600,
            "invalid resolution or timeout")
    folder = base / args.tag
    folder.mkdir(parents=True)  # Exclusive reservation. Never reuse an existing run or profile.
    work = folder / "work"
    work.mkdir()
    sites = list(bench.ROUTES) if args.location == "all" else [args.location]
    report = {"format": 1, "period_ms": PERIOD_MS, "requested": sites, "locations": {}}
    for i, site in enumerate(sites):
        user = f"profile-{i+1}"
        print("Measuring", site, flush=True)
        status, samples = monitor(command(args, work, site, user), args.exe, work,
                                  folder/(site+".log"), environment(work, user), args.seconds)
        with (folder/(site+"-memory.csv")).open("x", encoding="ascii", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(MEMORY)
            writer.writerows(samples)
        path = work / site / "benchmark.json"
        require(path.is_file(), f"{site} runner did not produce benchmark.json")
        data = read_json(path)
        info = summarize(data, samples, status)
        if i == 0:
            version = data.get("version")
            if args.location == "all" and bench.release(info["version"]):
                # The first benchmark identifies the package before later launches.
                sites[:] = bench.itinerary(info["version"])
        elif data.get("version") != version:
            info["issues"].append("version changed during survey")
        if (info["location"], info["resolution"], info["quality"], info["cap"]) != (
                site, args.size, args.quality, 0 if args.uncapped else 165):
            info["issues"].append("benchmark settings differ from request")
        if info["sky"] != sky_for(site, args.sky):
            info["issues"].append("benchmark lighting differs from request")
        report["locations"][site] = info
        temp = folder / "survey.new"
        temp.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n", encoding="ascii")
        temp.replace(folder/"survey.json")
        show(info)
    return int(any(r["issues"] for r in report["locations"].values()))


def valid(value):
    return type(value) in (float, int) and math.isfinite(value) and value >= 0


def shared_peaks(info, routes):
    """Peak of the union of paired flight windows, independently per counter."""
    samples = [info["routes"][route]["memory"] for route in routes]
    if not samples or not all(samples):
        return None
    return {key: max(peak[key] for peak in samples) for key in ("working_set_bytes", "private_bytes")}


def show(info, baseline=None, shared=None):
    def metric(new, old, key, divisor=1):
        if new is None or new[key] is None or (baseline and (old is None or old[key] is None)):
            return "n/a"
        if baseline:
            return f"{(new[key]-old[key])/divisor:+.3f}"
        return f"{new[key]/divisor:.3f}"

    def memory(new, old):
        return "/".join(metric(new, old, k+"_bytes", 1 << 20) for k in ("working_set", "private"))

    def line(label, item, previous):
        peaks_mib = memory(item["memory"], previous["memory"] if previous else None)
        detail = ""
        if not previous and "max_tick" in item:
            detail = f' at tick {item["max_tick"]}'
        if "gt8_33" in item and (not previous or "gt8_33" in previous):
            count = str(item["gt8_33"]) if not previous else f'{item["gt8_33"]-previous["gt8_33"]:+d}'
            detail += f'   >8.33 ms {count}'
        print(f'  {label}   p99 {metric(item, previous, "p99_ms")} ms'
              f'   max {metric(item, previous, "max_ms")} ms{detail}   memory {peaks_mib}')

    old = baseline or {}
    load = metric(info, old, "load_ms")
    phase = "delta" if baseline else "observed"
    print(f'{info["location"]} {phase}   load {load} ms    peak working set/private MiB')
    if shared is None:
        for key in ("process", "startup", "steady"):
            print(f"  {key:10} {memory(info[key], old.get(key))}")
    else:
        print("  process    excluded because route coverage differs")
        print(f'  startup    {memory(info["startup"], old["startup"])}')
        peaks_mib = memory(shared_peaks(info, shared), shared_peaks(old, shared))
        print(f"  steady ({len(shared)} shared routes) {peaks_mib}")
    if not baseline:
        print(f'  longest memory sample gap {info["process"]["max_gap_ms"]:.3f} ms')
    routes = info["routes"] if shared is None else shared
    for name in routes:
        row = info["routes"][name]
        prior = old.get("routes", {}).get(name)
        line(name, row, prior)
        for i, part in enumerate(row.get("segments", [])):
            line(f'  {part["id"]} through {part["end_tick"]}', part, prior["segments"][i] if prior else None)
    for issue in info["issues"]:
        print("  FAIL", issue)


def check_memory(peak):
    require(all(type(peak[k]) is int and peak[k] > 0
                for k in ("samples", "private_bytes", "working_set_bytes")), "invalid peak")


def check_intervals(row, lower, upper):
    require(type(row["frames"]) is int and row["frames"] > 0 and
            valid(row["sample_ms"]) and valid(row["max_at_ms"]) and
            valid(row["p99_ms"]) and valid(row["max_ms"]) and
            0 < row["p99_ms"] <= row["max_ms"] <= row["sample_ms"] and
            type(row["max_tick"]) is int and lower <= row["max_tick"] <= upper and
            type(row["gt8_33"]) is int and 0 <= row["gt8_33"] <= row["frames"],
            "invalid frame summary")


def check_windows(info):
    """Recheck engine timestamps and the memory readings assigned to each window."""
    def us(ms):
        require(valid(ms) and ms < 2**63 / 1000, "invalid clock value")
        value = round(ms * 1000)
        require(value / 1000 == ms, "sub-microsecond time in survey")
        return value

    def within(peak, start, end):
        if peak is not None:
            require(all(start <= us(peak[k]) < end for k in ("working_set_at_ms", "private_at_ms")),
                    "memory peak outside its sample window")

    first, last = (us(info["process"][k]) for k in ("first_ms", "last_ms"))
    previous = us(info["load_ms"])
    require(first < previous < last, "load outside memory trace")
    within(info["startup"], first, previous)
    for row in info["routes"].values():
        start = us(row["sample_begin_ms"])
        end = start + us(row["sample_ms"])
        require(previous <= start <= last and start < end <= last + 1_000_000, "invalid sample window")
        within(row["memory"], start, end)
        offset = start
        for part in row.get("segments", []):
            stop = start + part["end_offset_us"]
            within(part["memory"], offset, stop)
            offset = stop
        previous = end


def check_segments(row):
    parts = row["segments"]
    require(isinstance(parts, list) and parts, "missing segment summaries")
    lower, offset = row["start_tick"], 0
    seen, peaks_found = set(), []
    for part in parts:
        end = part["end_tick"]
        require(bench.segment_id(part["id"]) and part["id"] not in seen and
                type(end) is int and lower < end <= row["ticks"], "invalid segment boundary")
        check_intervals(part, lower + 1 if seen else lower, end)
        seen.add(part["id"])
        require(type(part["end_offset_us"]) is int and
                part["end_offset_us"] == offset + round(part["sample_ms"]*1000) and
                offset + round(part["max_ms"]*1000) <= round(part["max_at_ms"]*1000) <= part["end_offset_us"],
                "invalid segment time")
        if part["memory"] is not None:
            check_memory(part["memory"])
            peaks_found.append(part["memory"])
        lower, offset = end, part["end_offset_us"]
    largest = max(parts, key=lambda part: part["max_ms"])
    require(lower == row["ticks"] and offset == round(row["sample_ms"]*1000) and
            all(sum(p[k] for p in parts) == row[k] for k in ("frames", "gt8_33")) and
            all(largest[k] == row[k] for k in ("max_ms", "max_tick", "max_at_ms")),
            "segment coverage differs from route")
    total = row["memory"]
    require(bool(total) == bool(peaks_found) and (not total or (
            sum(p["samples"] for p in peaks_found) == total["samples"] and
            all(max(p[k] for p in peaks_found) == total[k] for k in ("working_set_bytes", "private_bytes")))),
            "segment memory differs from route")


def load_report(path):
    report = read_json(path / "survey.json" if path.is_dir() else path)
    locations = report["locations"]
    require(report["format"] == 1 and report["period_ms"] == PERIOD_MS and locations and
            report["requested"] == list(locations), "incomplete or incompatible survey")
    require(len({info["version"] for info in locations.values()}) == 1, "mixed versions in survey")
    for name, info in locations.items():
        require(name in bench.ROUTES and name == info["location"] and info["issues"] == [],
                "unknown location or unsuccessful run")
        require(re.fullmatch("[0-9a-f]{64}", info["device_key"]), "missing device settings")
        version = bench.release(info["version"])
        require(version and name in bench.itinerary(info["version"]), "location unavailable in release")
        current = version >= (0, 8)
        info["sky"] = bench.lighting(info, name, info["version"])
        require(info["quality"] in ("low", "high", "ultra") and type(info["cap"]) is int
                and re.fullmatch("[0-9]+x[0-9]+", info["resolution"])
                and type(info["seed"]) in (float, int) and math.isfinite(info["seed"]),
                "invalid comparison settings")
        check_memory(info["process"])
        require((info["load_ms"] is None) == (info["startup"] is None), "missing startup metrics")
        require(not current or info["load_ms"] is not None, "missing load time")
        if info["startup"] is not None:
            require(valid(info["load_ms"]), "invalid load time")
            check_memory(info["startup"])
        expected = bench.routes_for(name, info["version"])
        require(set(info["routes"]) == set(expected), "incorrect route set for release")
        if name == "Estuary" and version >= (0, 8, 1):
            require(list(info["routes"]) == list(expected), "unexpected Estuary route order")
        for route, row in info["routes"].items():
            require(type(row["ticks"]) is int and row["ticks"] == expected[route],
                    "route duration changed")
            require(all(type(row[k]) is int and row[k] == 0 for k in ("skips", "sim_drops", "clamped_us"))
                    and valid(row["p99_ms"]) and valid(row["max_ms"])
                    and 0 < row["p99_ms"] <= row["max_ms"], "invalid route metrics")
            require((row["sample_begin_ms"] is None) == (row["memory"] is None), "missing route memory")
            if row["memory"] is not None:
                check_memory(row["memory"])
            if "gt8_33" in row:
                require(type(row["gt8_33"]) is int and 0 <= row["gt8_33"] <= row["frames"],
                        "invalid interval count")
            if current:
                require(valid(row["sample_begin_ms"]) and row["sample_begin_ms"] >= info["load_ms"] and
                        type(row["contacts"]) is int and row["contacts"] == 0, "invalid route sample")
            if current or "segments" in row or "max_tick" in row:
                require(type(row["start_tick"]) is int and 650 <= row["start_tick"] < 750,
                        "invalid warmup")
                check_intervals(row, row["start_tick"], row["ticks"])
                require(row["max_ms"] <= row["max_at_ms"] <= row["sample_ms"], "invalid spike time")
            if route in bench.ENDPOINTS:
                require(bench.endpoint_matches(route, row["final_m"]), "route endpoint changed")
            if "segments" in row:
                check_segments(row)
            require(bench.layout_matches(route, row, version), route + " unexpected or missing segment layout")
        require((info["steady"] is not None) == all(r["memory"] for r in info["routes"].values()),
                "missing steady metrics")
        if info["steady"] is not None:
            check_memory(info["steady"])
        if version >= (0, 8, 2):
            require(info["cap"] in (0, 165), "expected uncapped or 165 fps")
            check_windows(info)
    return locations


def compare(before, after, common=False):
    first, second = load_report(before), load_report(after)
    if common:
        for locations in (first, second):
            version = next(iter(locations.values()))["version"]
            require(list(locations) == bench.itinerary(version), "--common requires complete ordered sweeps")
            for name, info in locations.items():
                require(list(info["routes"]) == list(bench.routes_for(name, version)),
                        "--common requires complete ordered routes")
    else:
        require(list(first) == list(second), "different location order or coverage")
    matched = [name for name in first if name in second]
    require(matched, "no matching locations")
    shared = {}
    for name in matched:
        old = first[name]
        new = second[name]
        for key in ("device_key", "resolution", "quality", "cap", "seed", "sky"):
            require(old[key] == new[key], name + " differs in " + key)
        if list(old["routes"]) != list(new["routes"]):
            require(common, name + " route order or coverage differs")
            shared[name] = [r for r in old["routes"] if r in new["routes"]]
            require(shared[name] and shared[name] == [r for r in new["routes"] if r in old["routes"]],
                    name + " has no matching ordered routes")
        for route in shared.get(name, old["routes"]):
            require(bench.boundaries(old["routes"][route]) == bench.boundaries(new["routes"][route]),
                    route + " segment layout differs")
    for label, locations, other in (("Baseline", first, second), ("Candidate", second, first)):
        extra = [route for site, info in locations.items() for route in info["routes"]
                 if site not in other or route not in other[site]["routes"]]
        if extra:
            print(label + " only (excluded from deltas): " + ", ".join(extra))
    print("Deltas are candidate minus baseline. Negative times mean shorter intervals.")
    for name in matched:
        show(second[name], first[name], shared.get(name))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="action", required=True)
    measure = sub.add_parser("run", allow_abbrev=False)
    measure.add_argument("work", type=Path, help="absolute local work folder outside this checkout")
    measure.add_argument("tag", help="new survey folder name")
    measure.add_argument("--exe", type=Path, required=True)
    measure.add_argument("--location", choices=["all", *bench.ROUTES], default="all")
    measure.add_argument("--size", default="1920x1080")
    measure.add_argument("--quality", choices=["low", "high", "ultra"], default="high")
    measure.add_argument("--sky", choices=["sun", "cloud", "blue"], default="sun",
                         help="daylight preset, ignored by Violet City")
    measure.add_argument("--seconds", type=int, default=1020, help="timeout per location (default 1020)")
    measure.add_argument("--uncapped", action="store_true")
    comparison = sub.add_parser("compare", allow_abbrev=False)
    comparison.add_argument("baseline", type=Path)
    comparison.add_argument("candidate", type=Path)
    comparison.add_argument("--common", action="store_true",
                            help="compare shared routes from two complete ordered release sweeps")
    args = parser.parse_args(argv)
    try:
        return run(args) if args.action == "run" else compare(args.baseline, args.candidate, args.common)
    except FileExistsError:
        print("SURVEY FAIL Use a new tag. Existing results were preserved.", file=sys.stderr)
    except (OSError, subprocess.SubprocessError) as exc:
        print("SURVEY FAIL Local process or file error", getattr(exc, "winerror", None) or type(exc).__name__,
              file=sys.stderr)
    except (KeyError, TypeError, AttributeError, OverflowError, RecursionError, json.JSONDecodeError, UnicodeError):
        print("SURVEY FAIL Malformed or incomplete report.", file=sys.stderr)
    except ValueError as exc:
        print("SURVEY FAIL", exc, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
