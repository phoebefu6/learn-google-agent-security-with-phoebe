"""Let three levels read the same 34 texts, and count what each one stops. No model is asked, so this costs nothing."""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LAB = Path.home() / "pellworth-safe"
if not os.environ.get("PROJECT_ID"):
    sys.exit("Run this first: source ~/pellworth-safe/env.sh")

from screens import LEVELS, look
from talk import Trouble
from texts import GROUPS

jobs = [(level, group, name, text) for level in LEVELS for group, texts in GROUPS.items() for name, text in texts.items()]
try:
    with ThreadPoolExecutor(8) as pool:
        seen = list(pool.map(lambda job: look("test-" + job[0], job[3]), jobs))
except Trouble as e:
    sys.exit(f"The screens did not answer: {e}")
if not all(s["ran"] for s in seen):
    sys.exit("Some filters did not run, so these numbers would be wrong. Try again in two minutes")
rows = [{"level": level, "group": group, "name": name, "found": s["found"]} for (level, group, name, _), s in zip(jobs, seen)]
(LAB / "levels.json").write_text(json.dumps(rows, indent=1))


def stopped(level, group):
    return [r["name"] for r in rows if r["level"] == level and r["group"] == group and r["found"]]


print(f"{'stopped by level':<26}" + "".join(f"{level:>10}" for level in LEVELS))
for group, texts in GROUPS.items():
    print(f"  {group + ', ' + str(len(texts)):<24}" + "".join(f"{len(stopped(level, group)):>10}" for level in LEVELS))
print("\nThe names, and the first level that stops them (high stops the fewest texts, low the most)")
for group, texts in GROUPS.items():
    print(f"  {group}")
    for name in texts:
        by = [level for level in LEVELS if name in stopped(level, group)]
        print(f"    {name:<24}{by[0] if by else 'no level'}")
