"""Informational cold-process timings, including startup and firmware settle."""
import hashlib
import statistics
import subprocess
import sys
import time
from pathlib import Path

from vectors import FROZEN

stage = Path(sys.argv[1])
prefix = ["xcrun", "simctl", "spawn", sys.argv[2]] if len(sys.argv) > 2 else []
times = []
for n in range(8):
    out = stage / f"time-{n}.bin"
    command = prefix + [stage / "open", "core", stage / "inputs.bin", out]
    start = time.perf_counter()
    subprocess.run(command, check=True, timeout=60)
    times.append(time.perf_counter() - start)
    if hashlib.sha256(out.read_bytes()).hexdigest() != FROZEN["open"]:
        raise ValueError("Timing replay differed from Windows")
# For eight samples, the nearest-rank P95 is the maximum.
print(f"8 cold processes, median {statistics.median(times):.4f} s, P95 {max(times):.4f} s")
