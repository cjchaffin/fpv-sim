"""Read paired Kiln inspection PNGs. Requires Pillow and NumPy. Writes only stdout."""
import argparse
import csv
from pathlib import Path
import sys

import numpy as np
from PIL import Image

VIEWS = {
    "Northbank": ("apron_plan", "central_yard", "hall", "exit", "broken_sash"),
    "Tideway": ("pier", "deck", "portals"),
    "Mesa": ("mesa_sun", "mesa_rail", "mesa_chimney"),
    "Meridian": ("ribbon_pass", "crown_drop", "garage_row"),
    "Violet": ("violet", "spire", "arcade"),
}

# Signed differences between the median luma of two fixed landmarks. Each
# rectangle uses (left, top, right, bottom) with exclusive right/bottom.
PROBES = {
    "broken_sash": ((1035, 420, 1195, 660), (850, 420, 1010, 660)),  # pane - opening
    "hall": ((910, 550, 1000, 609), (856, 550, 880, 609)),  # doorway - left jamb
    "pier": ((923, 413, 1029, 475), (923, 332, 1029, 390)),  # white - red band
    "mesa_chimney": ((645, 350, 760, 380), (848, 350, 968, 380)),  # rim - shaft
    "ribbon_pass": ((932, 296, 972, 305), (932, 340, 972, 349)),  # gold ring - sky
    "garage_row": ((579, 551, 604, 576), (579, 516, 604, 541)),  # stripe - pillar
}


def capture(path):
    with Image.open(path, formats=["PNG"]) as image:
        if image.size != (1920, 1080) or image.mode not in ("RGB", "RGBA"):
            raise ValueError(f"{path.name} needs a 1920x1080 RGB or RGBA capture")
        pixels = np.asarray(image)
        if image.mode == "RGBA" and pixels[:, :, 3].min() != 255:
            raise ValueError(f"{path.name} has transparent pixels")
        return pixels[:, :, :3]


def measure(rgb):
    # Display-referred Rec. 709 luma coefficients, rounded to 8-bit code values.
    weighted = rgb @ np.array([2126, 7152, 722], dtype=np.uint32)
    y = ((weighted + 5000) // 10_000).astype(np.int16)
    hist = np.bincount(y.ravel(), minlength=256)
    lo, mid, hi = np.searchsorted(hist.cumsum(), y.size * np.array([.01, .50, .99]))
    tiles = y.reshape(27, 40, 48, 40).std(axis=(1, 3))
    # Coarse adjacent-cell differences provide a pose sanity check. They can
    # also change with shadows, so keep them descriptive.
    cells = y.reshape(135, 8, 240, 8).mean(axis=(1, 3))
    edges = np.concatenate([np.abs(np.diff(cells, axis=i)).ravel() for i in (0, 1)])
    edges -= edges.mean()
    magnitude = np.linalg.norm(edges)
    if magnitude == 0:
        raise ValueError("No spatial signal for registration")
    scale = 100 / y.size
    values = dict(p01=int(lo), p50=int(mid), p99=int(hi),
                  black=scale * np.count_nonzero(weighted == 0), dark=scale * hist[:13].sum(),
                  bright=scale * hist[245:].sum(), white=scale * np.count_nonzero(weighted == 255 * 10_000),
                  channel=scale * np.count_nonzero((rgb == 255).any(axis=2)),
                  local=np.median(tiles), center=np.median(tiles[7:20, 12:36]))
    return values, y, (edges / magnitude).astype(np.float32)


def compare(root, prefixes):
    poses = {}
    rows = []
    for location, views in VIEWS.items():
        for view in views:
            for index, prefix in enumerate(prefixes):
                path = root / (prefix + location) / (view + ".png")
                try:
                    rgb = capture(path)
                    metrics, y, edges = measure(rgb)
                except (ValueError, OSError) as error:
                    raise ValueError(f"{path.parent.name}/{path.name} failed ({error})") from error
                if index == 0:
                    original, reference = rgb, y
                    poses[view] = edges
                probe = ""
                if view in PROBES:
                    a, b = (np.median(y[top:bottom, left:right])
                            for left, top, right, bottom in PROBES[view])
                    probe = a - b
                diff = np.abs(rgb.astype(np.int16) - original)
                metrics.update(probe=probe, mae=np.abs(y - reference).mean(),
                               changed=int(np.count_nonzero(diff.any(axis=2))), peak=int(diff.max()))
                rows.append((dict(series=prefix, site=location, view=view, **metrics), edges))
    # Unit-length centered signatures make the dot product a correlation.
    for row, edges in rows:
        scores = {name: np.dot(edges, reference) for name, reference in poses.items()}
        row.update(edge_r=scores[row["view"]], nearest=max(scores, key=scores.get))
        yield row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Directory containing <prefix><site> folders")
    parser.add_argument("baseline")
    parser.add_argument("candidate", nargs="+")
    args = parser.parse_args()
    prefixes = [args.baseline, *args.candidate]
    for prefix in prefixes:
        if not prefix.replace("-", "").replace("_", "").isalnum():
            parser.error("Use a capture prefix without path separators")
    try:
        rows = list(compare(args.root, prefixes))
    except ValueError as error:
        parser.error(str(error))
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({key: round(float(value), 5) if isinstance(value, np.floating) else value
                         for key, value in row.items()})


if __name__ == "__main__":
    main()
