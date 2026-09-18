#!/usr/bin/env python3
"""Build an arm-anonymised pool of bodies for the single-body grader.

Usage: ./build_pool.py <out-dir> <arm>=<run-dir> [<arm>=<run-dir> ...]

`anchors` is accepted as a run-dir value and resolves to anchors/.

Each body is copied to <out-dir>/bodies/<8-hex>.md and the mapping is written to
<out-dir>/KEY.json, outside bodies/, so a grader handed one file cannot reach it.
Ids are a hash of arm+scenario, so a re-run produces the same ids and the same
grade files line up.
"""
import hashlib
import json
import pathlib
import re
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
BANNER = re.compile(
    r"❌\s*\*\*This issue is not open for contribution.*?guidelines</a>\*\*[^\n]*\n",
    re.S)
IMG = re.compile(r"<img[^>]*>")


def clean(text):
    return re.sub(r"\n{3,}", "\n\n", BANNER.sub("", IMG.sub("", text))).strip() + "\n"


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    out = pathlib.Path(sys.argv[1])
    if out.exists():
        shutil.rmtree(out)
    (out / "bodies").mkdir(parents=True)

    key = {}
    for spec in sys.argv[2:]:
        arm, _, path = spec.partition("=")
        src = HERE / "anchors" if path == "anchors" else pathlib.Path(path)
        for f in sorted(src.glob("*.md")):
            bid = hashlib.sha256(f"{arm}/{f.stem}".encode()).hexdigest()[:8]
            (out / "bodies" / f"{bid}.md").write_text(
                clean(f.read_text(encoding="utf-8")), encoding="utf-8")
            key[bid] = {"arm": arm, "scenario": f.stem}
    (out / "KEY.json").write_text(json.dumps(key, indent=1), encoding="utf-8")

    by_arm = {}
    for v in key.values():
        by_arm[v["arm"]] = by_arm.get(v["arm"], 0) + 1
    print(f"{len(key)} bodies: " + ", ".join(f"{a}={n}" for a, n in sorted(by_arm.items())))
    for bid in sorted(key):
        print(bid)


if __name__ == "__main__":
    main()
