#!/usr/bin/env python3
"""Build blind pair directories for the pairwise grader.

Usage: ./build_pairs.py <red-run-dir> <out-dir>

For each scenario present in both the run dir and anchors/, writes:

    <out-dir>/<scenario>/order1/{a.md,b.md}   skill = a, human = b
    <out-dir>/<scenario>/order2/{a.md,b.md}   skill = b, human = a
    <out-dir>/KEY.json                        which is which

The key lives at the out-dir root, never inside an order directory, because a
grader is handed one order directory and must not be able to read it.

Bodies are copied verbatim except for the org contribution banner, which the
issue template injects into human issues and no author wrote. Leaving it in
would label the human body for the grader.
"""
import json
import pathlib
import re
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
ANCHORS = HERE / "anchors"

BANNER = re.compile(
    r"❌\s*\*\*This issue is not open for contribution.*?guidelines</a>\*\*[^\n]*\n",
    re.S)
IMG = re.compile(r"<img[^>]*>")


def clean(text):
    text = BANNER.sub("", IMG.sub("", text))
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    run, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    if out.exists():
        shutil.rmtree(out)

    key = {}
    for red in sorted(run.glob("*.md")):
        anchor = ANCHORS / red.name
        if not anchor.exists():
            print(f"skip {red.stem}: no anchor", file=sys.stderr)
            continue
        skill, human = clean(red.read_text()), clean(anchor.read_text())
        for order, (a, b) in (("order1", (skill, human)), ("order2", (human, skill))):
            d = out / red.stem / order
            d.mkdir(parents=True)
            (d / "a.md").write_text(a, encoding="utf-8")
            (d / "b.md").write_text(b, encoding="utf-8")
            key[f"{red.stem}/{order}"] = {
                "a": "skill" if order == "order1" else "human",
                "b": "human" if order == "order1" else "skill",
            }
        print(f"{red.stem}: order1/order2 written")

    (out / "KEY.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    print(f"\n{len(key)} pair dirs, key at {out / 'KEY.json'}")


if __name__ == "__main__":
    main()
