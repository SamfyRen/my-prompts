"""Write a local visual inspection page from existing measure.py results. No image I/O."""
from pathlib import Path
from urllib.parse import quote
import argparse
import json
import math
import os
import string


def read_row(photo, label, base, metrics_dir):
    photo = photo.resolve(strict=True)
    path = (metrics_dir or photo.parent) / (photo.stem + ".measure.json")
    item = json.loads(path.read_text(encoding="utf-8-sig"))
    p = item["points"]
    def midpoint(a, b):
        return [(v + w)/2 for v, w in zip(p[str(a)], p[str(b)])]
    l = midpoint(33, 133)
    r = midpoint(362, 263)
    unit = math.dist(l, r)
    if not math.isfinite(unit) or unit < 2:
        raise ValueError(f"Unusable eye landmarks: {photo.name}")
    try:
        uri = quote(Path(os.path.relpath(photo, base)).as_posix(), safe="/.")
    except ValueError:
        uri = photo.as_uri()
    mid = [(x + y)/2 for x, y in zip(l, r)]
    theta = math.atan2(r[1] - l[1], r[0] - l[0])
    # Eye corners define position, roll, and uniform scale. Do not fit the jaw or nose.
    def project(i):
        x, y = p[str(i)]
        u, v = (x-mid[0])/unit, (y-mid[1])/unit
        return [round(u*math.cos(theta)+v*math.sin(theta), 5),
                round(v*math.cos(theta)-u*math.sin(theta), 5)]
    lines = {key: [project(i) for i in item["lines"][key]]
             for key in ("jaw", "low_l", "low_r", "seam")}
    lines["wings"] = [project(i) for i in (98, 327)]
    metrics = item["metrics"]
    return dict(label=label, uri=uri, size=[item["width"], item["height"]],
                center=mid, unit=unit, angle=theta, lines=lines,
                values=[metrics["jaw_mouth"], metrics["jaw_half"], metrics["nose_gap"],
                        metrics["lip_height"], metrics["gaze"]])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("reference", type=Path)
    cli.add_argument("results", nargs="+", type=Path)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--metrics-dir", type=Path)
    cli.add_argument("--split", type=int, help="Number of results before the second group")
    cli.add_argument("--start", nargs="+", help="One initial label per group, e.g. A F")
    cli.add_argument("--title", default="人物外貌复核")
    cli.add_argument("--notes", type=Path, help="Optional local UTF-8 plain text")
    args = cli.parse_args()
    count = len(args.results)
    if count > 26 or (args.split is not None and not 1 <= args.split < count):
        cli.error("Use up to 26 results with at least one image per group.")
    out = args.out.resolve()
    if out.suffix.lower() != ".html":
        cli.error("Use a new .html destination.")
    paths = [args.reference] + args.results
    if args.metrics_dir and len({i.stem.casefold() for i in paths}) != len(paths):
        cli.error("Use unique stems with --metrics-dir.")
    labels = ["原照"] + list(string.ascii_uppercase[:count])
    groups = [labels[1:]] if args.split is None else [labels[1:args.split+1], labels[args.split+1:]]
    current = args.start or [g[0] for g in groups]
    if len(current) != len(groups) or not all(k in g for k, g in zip(current, groups)):
        cli.error("Select exactly one existing --start letter per group.")
    data = dict(title=args.title, groups=groups, current=current,
                rows=[read_row(photo, name, out.parent, args.metrics_dir) for name, photo in zip(labels, paths)],
                notes=args.notes.read_text(encoding="utf-8-sig") if args.notes else "")
    template = (Path(__file__).resolve().parents[1] / "assets" / "review.html").read_text(encoding="utf-8")
    raw = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    out.parent.mkdir(exist_ok=True, parents=True)
    with out.open("x", encoding="utf-8") as f:
        f.write(template.replace("__REVIEW_INPUT__", raw))
    print(out)


if __name__ == "__main__":
    main()
