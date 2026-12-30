"""Stage an isolated Godot Workbench check without native extensions."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]
FILES = ("PartReview.gd", "Profiles.gd", "aircraft/BuildEdit.gd", "aircraft/Match.gd",
         "aircraft/ModesView.gd", "catalog/Catalog.gd", "catalog/PartsData.gd",
         "catalog/Fleet.gd", "catalog/Kit.gd")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--godot", default="godot")
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    work = args.work.resolve()
    if work.is_relative_to(ROOT):
        parser.error("Use a scratch directory outside the checkout.")
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        base = Path(tmp)
        for name in FILES:
            dest = base / name
            dest.parent.mkdir(exist_ok=True)
            shutil.copyfile(ROOT / "game" / name, dest)
        shutil.copyfile(Path(__file__).with_name("ClassReview.gd"), base / "ClassReview.gd")
        (base / "project.godot").write_text(
            'config_version=5\n[application]\nconfig/name="CatalogFixture"\n'
            'config/use_custom_user_dir=true\n', encoding="utf-8")
        data = base / "Library/Application Support" if sys.platform == "darwin" else base
        env = dict(os.environ, HOME=tmp, APPDATA=tmp, XDG_DATA_HOME=tmp,
                   KILN_CLASS_ROOT=str(data / "CatalogFixture"))
        run = subprocess.run([args.godot, "--headless", "--path", tmp, "--script", "ClassReview.gd"],
                             env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             encoding="utf-8", timeout=45)
        print(run.stdout, end="")
        if (run.returncode or not re.search(r"CLASS REVIEW [1-9]\d* checks, 0 failures", run.stdout)
                or re.search(r"ERROR:|ObjectDB.*leaked|resources still in use", run.stdout)):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
