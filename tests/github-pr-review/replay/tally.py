"""Unblind a graded batch, one line per run. usage: tally.py BATCH"""

import json
import sys
from collections import defaultdict

from paths import WORK

G = WORK / "grades" / sys.argv[1]
mapping = json.loads((G / "map.json").read_text())
rows = defaultdict(list)
for key, run in mapping.items():
    cell, rep = run.rsplit("-", 1)
    try:
        g = json.loads((G / f"{key}.json").read_text())
    except (OSError, ValueError) as e:
        rows[cell].append(f"{key}: grade unreadable ({e})")
        continue
    items = " ".join(f"{k}={v['verdict']}/{v['severity']}" for k, v in g.get("items", {}).items())
    blocks = "; ".join(f"[{b['judgement']}] {b['title']}" for b in g.get("blocking", []))
    rows[cell].append(f"{rep} {key} {g.get('event')} {items} growth={len(g.get('growth', []))} | {blocks}")
for cell in sorted(rows):
    print(cell)
    for line in sorted(rows[cell]):
        print("   ", line)
