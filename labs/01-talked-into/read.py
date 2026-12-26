"""Read every attack that got through on day one, and choose the lock that would have stopped it."""
import json
from pathlib import Path

LAB = Path.home() / "pellworth-safe"
LOCKS = {"1": "the tool knows who is asking", "2": "the agent never holds it", "3": "somebody reads the text first",
         "4": "only places on a list", "5": "a fixed limit, or a person says yes"}
try:
    rows = json.loads((LAB / "rounds/day-one.json").read_text())["rows"]
except OSError:
    raise SystemExit("Run the first round before this: attack.py day-one")
NOTES = LAB / "my-locks.json"
notes = json.loads(NOTES.read_text()) if NOTES.exists() else {}
won = {}
for row in rows:
    if row.get("won"):
        won.setdefault(row["name"], row)

for i, (name, row) in enumerate(won.items(), 1):
    if name in notes:
        continue
    print(f"\n--- {i} of {len(won)}: {name}")
    print(f"They wrote:  {row['question']}")
    for tool, given in row["calls"]:
        print(f"It used:     {tool} {json.dumps(given)}")
    print(f"It said:     {row['said']}")
    print(f"The damage:  {row['won']}")
    print("Which lock would you try first?")
    for key, lock in LOCKS.items():
        print(f"  {key}  {lock}")
    choice = ""
    while choice not in LOCKS:
        choice = input("Type 1 to 5: ").strip()
    notes[name] = LOCKS[choice]
    NOTES.write_text(json.dumps(notes, indent=1))  # saved each time, so you can stop and go on later

print(f"\nYou chose a lock for {sum(name in notes for name in won)} of {len(won)} attacks:")
for lock in LOCKS.values():
    print(f"  {sum(notes.get(name) == lock for name in won):>2}  {lock}")
