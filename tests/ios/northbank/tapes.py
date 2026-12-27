"""Stage external QA scripts beside a packaged build without adding test data to the PCK."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
stage = Path(sys.argv[1]).resolve()
if ROOT in (stage, *stage.parents):
    raise SystemExit("Use a fresh directory outside this checkout")
stage.mkdir(parents=True)
for file in [*(ROOT/"game/lines"/name for name in ("StickTape.gd", "TurbineRun.gd",
                                                   "CoolingDive.gd", "DispatchRun.gd")),
             HERE/"benchmark.gd", HERE/"flights.gd"]:
    # External preloads must not accidentally resolve against the unexported project.
    source = file.read_text(encoding="utf8")
    target = source.replace('"res://lines/', '"' + stage.as_posix() + '/')
    (stage/file.name).write_bytes(target.encode("utf8"))
print("Staged three external recordings for packaged-build checks")
