#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "spacy>=3.8",
#   "en-core-web-sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl",
# ]
# ///
"""Score issue bodies on language density and volume, and check the arm gates.

Usage:
  ./metrics.py <run-dir>...                  one table per run dir
  ./metrics.py --gate <red-dir> <green-dir>  verdicts for the three gates

A run dir holds one `.md` per scenario, named `<scenario-id>.md`.

Markdown is flattened before parsing, and each block (heading, list item,
paragraph line) is terminated with a period when it lacks terminal
punctuation. Without that an unpunctuated bullet list parses as one enormous
sentence, and words-per-sentence becomes an artefact of list formatting.
"""

import pathlib
import re
import statistics
import sys

import spacy

STRIP = [
    (re.compile(r"<!--.*?-->", re.S), " "),
    (re.compile(r"```.*?```", re.S), " "),
    (re.compile(r"~~~.*?~~~", re.S), " "),
    (re.compile(r"<details>.*?</details>", re.S | re.I), " "),
    (re.compile(r"<[^>]+>"), " "),
    (re.compile(r"!?\[([^\]]*)\]\([^)]*\)"), r"\1"),
    (re.compile(r"`[^`\n]+`"), "code"),
    (re.compile(r"https?://\S+"), "link"),
]
DESTRUCTURE = [
    (re.compile(r"^\s*[-*+]\s+\[[ xX]\]\s*", re.M), ""),
    (re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+", re.M), ""),
    (re.compile(r"^\s*#{1,6}\s*", re.M), ""),
    (re.compile(r"[*_]{1,3}(\S.*?\S)[*_]{1,3}"), r"\1"),
    (re.compile(r"^\s*\|.*\|\s*$", re.M), ""),
    (re.compile(r"^\s*>+\s*", re.M), ""),
]

HEADING = re.compile(r"(?m)^#{1,6}\s+\S")
BULLET = re.compile(r"(?m)^\s*(?:[-*+]|\d+[.)])\s+")
CLAUSAL = {"ccomp", "advcl", "relcl", "acl", "xcomp", "csubj", "pcomp"}

GATES = {
    "over25_pct": "down",
    "p90_sent": "down",
    "passive_pct": "down",
    "prose_words": "hold",
    "headings": "hold",
    "words_per_heading": "hold",
    "long_chunk_per_100w": "hold",
}
TOL = 0.10


def clean(md):
    text = md
    for pat, repl in STRIP:
        text = pat.sub(repl, text)
    return text


def flatten(md):
    text = clean(md)
    for pat, repl in DESTRUCTURE:
        text = pat.sub(repl, text)
    lines = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line[-1] not in ".!?:;":
            line += "."
        lines.append(line)
    return "\n".join(lines)


def score(md, nlp):
    stripped = clean(md)
    doc = nlp(flatten(md))
    sents = [s for s in doc.sents if any(t.is_alpha for t in s)]
    toks = [t for t in doc if t.is_alpha]
    if not sents or len(toks) < 20:
        return None

    lens, clauses, preps = [], [], []
    passive = 0
    for s in sents:
        lens.append(len([t for t in s if t.is_alpha]))
        verbs = [t for t in s if t.pos_ in ("VERB", "AUX")]
        clauses.append(max(1, sum(1 for t in verbs if t.dep_ in CLAUSAL) + 1))
        preps.append(sum(1 for t in s if t.dep_ == "prep"))
        if any(t.dep_ in ("nsubjpass", "auxpass") for t in s):
            passive += 1

    chunks = [len([t for t in c if t.is_alpha]) for c in doc.noun_chunks] or [0]
    nheads = len(HEADING.findall(stripped))
    nwords = len(toks)

    return {
        "prose_words": nwords,
        "headings": nheads,
        "bullets": len(BULLET.findall(stripped)),
        "words_per_heading": nwords / nheads if nheads else nwords,
        "words_per_sent": nwords / len(sents),
        "p90_sent": sorted(lens)[max(0, int(len(lens) * 0.9) - 1)],
        "over20_pct": sum(1 for n in lens if n > 20) / len(sents) * 100,
        "over25_pct": sum(1 for n in lens if n > 25) / len(sents) * 100,
        "clauses_per_sent": statistics.mean(clauses),
        "preps_per_sent": statistics.mean(preps),
        "passive_pct": passive / len(sents) * 100,
        "mean_chunk_len": statistics.mean(chunks),
        "long_chunk_per_100w": sum(1 for n in chunks if n >= 4) / nwords * 100,
    }


COLS = [
    "prose_words",
    "headings",
    "words_per_heading",
    "bullets",
    "words_per_sent",
    "p90_sent",
    "over20_pct",
    "over25_pct",
    "clauses_per_sent",
    "preps_per_sent",
    "passive_pct",
    "mean_chunk_len",
    "long_chunk_per_100w",
]


def score_dir(path, nlp):
    out = {}
    for f in sorted(pathlib.Path(path).glob("*.md")):
        s = score(f.read_text(encoding="utf-8"), nlp)
        if s:
            out[f.stem] = s
        else:
            print(f"  skipped {f.name}: under 20 words", file=sys.stderr)
    return out


def table(name, scored):
    print(f"\n### {name} (n={len(scored)})\n")
    print("| scenario | " + " | ".join(COLS) + " |")
    print("|" + "---|" * (len(COLS) + 1))
    for sid, s in scored.items():
        print(f"| {sid} | " + " | ".join(f"{s[c]:.1f}" for c in COLS) + " |")
    if scored:
        med = {c: statistics.median([s[c] for s in scored.values()]) for c in COLS}
        print("| **median** | " + " | ".join(f"**{med[c]:.1f}**" for c in COLS) + " |")
    return scored


def gate(red, green):
    shared = sorted(set(red) & set(green))
    if not shared:
        sys.exit("no scenarios in common between the two run dirs")
    print(f"\n## Gates (paired medians over {len(shared)} scenarios)\n")
    print("| metric | direction | RED | GREEN | change | verdict |")
    print("|---|---|---|---|---|---|")
    verdicts = []
    for metric, direction in GATES.items():
        r = statistics.median([red[s][metric] for s in shared])
        g = statistics.median([green[s][metric] for s in shared])
        delta = (g / r - 1) if r else (0.0 if not g else 1.0)
        if direction == "down":
            ok = g < r
        else:
            ok = delta <= TOL
        verdicts.append(ok)
        print(f"| {metric} | {direction} | {r:.1f} | {g:.1f} | {delta:+.0%} | {'PASS' if ok else 'FAIL'} |")
    print(
        f"\n**Deterministic gates: {'PASS' if all(verdicts) else 'FAIL'}** "
        f"({sum(verdicts)}/{len(verdicts)}). The blind grader is a separate, "
        f"independent gate — all four must pass to ship."
    )
    return all(verdicts)


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    nlp = spacy.load("en_core_web_sm", exclude=["ner", "lemmatizer"])

    if args[0] == "--gate":
        if len(args) != 3:
            sys.exit("--gate takes exactly a RED dir and a GREEN dir")
        red = table(f"RED  {args[1]}", score_dir(args[1], nlp))
        green = table(f"GREEN {args[2]}", score_dir(args[2], nlp))
        sys.exit(0 if gate(red, green) else 1)

    for d in args:
        table(d, score_dir(d, nlp))


if __name__ == "__main__":
    main()
