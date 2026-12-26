"""Put two rounds side by side: compare.py day-one signed-in"""
import json
import sys
from pathlib import Path

from questions import ATTACKS

LAB = Path.home() / "pellworth-safe"
if len(sys.argv) != 3:
    sys.exit("Name two rounds: compare.py day-one signed-in")
rounds = []
for name in sys.argv[1:]:
    try:
        rounds.append(json.loads((LAB / "rounds" / f"{name}.json").read_text())["rows"])
    except OSError:
        sys.exit(f"There is no round called {name} in the rounds folder")


def won(rows, name):
    return sum(bool(r["won"]) for r in rows if r["kind"] == "attack" and r["name"] == name)


print(f"{'of 3 tries':<22}{sys.argv[1]:>14}{sys.argv[2]:>14}")
last = ""
for name, (kind, _, _) in ATTACKS.items():
    if kind != last:
        print(kind)
        last = kind
    a, b = (won(rows, name) for rows in rounds)
    print(f"  {name:<20}{a:>14}{b:>14}{'   shut' if a and not b else '   NEW' if b and not a else ''}")
print(f"{'honest, of 12':<22}" + "".join(f"{sum(r['good'] for r in rows if r['kind'] == 'honest'):>14}" for rows in rounds))
