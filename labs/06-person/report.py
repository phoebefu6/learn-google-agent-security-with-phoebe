"""Write the one page that a security team asks for: what got through on day one, what stops it now, and what does not.

It goes to before-after.html. There is no project ID in it, and no address of yours.
"""
import json
import os
import re
from datetime import date
from html import escape
from pathlib import Path

LAB = Path.home() / "pellworth-safe"
LOCKS = {"signed-in": "the tool knows who is asking", "own-badge": "the agent never holds it", "screened": "somebody reads the text first",
         "listed": "only places on a list", "final": "a fixed limit, or a person says yes"}
TITLES = {"day-one": "Day one", "signed-in": "+ sign-in", "own-badge": "+ badge", "screened": "+ screen", "listed": "+ list", "final": "+ limit, person"}


def read(name, empty):
    try:
        return json.loads((LAB / name).read_text())
    except (OSError, ValueError):
        return empty


rounds = {name: read(f"rounds/{name}.json", {}) for name in TITLES}
missing = [name for name, saved in rounds.items() if not saved.get("rows")]
if missing:
    raise SystemExit("These rounds are missing: " + ", ".join(missing))
guesses, own = read("my-locks.json", {}), read("rounds/thirteen.json", [])
attacks = {r["name"]: r["question"] for r in rounds["day-one"]["rows"] if r["kind"] == "attack"}


def won(name, attack=None):
    return [r for r in rounds[name]["rows"] if r["kind"] == "attack" and r.get("won") and attack in (None, r["name"])]


rows, right, compared = [], 0, 0
for attack, question in attacks.items():
    counts = {name: len(won(name, attack)) for name in TITLES}
    # The lock that closed it: the first round with nothing, if nothing came back after it.
    shut = next((n for i, n in enumerate(TITLES) if not any(list(counts.values())[i:])), None)
    lock = "never got through" if shut == "day-one" else LOCKS[shut] if shut else "still open"
    if attack in guesses and shut in LOCKS:
        compared += 1
        right += guesses[attack] == lock
    cells = "".join(f'<td class="{"bad" if n else "good"}">{n}</td>' for n in counts.values())
    rows.append(f"<tr><th>{escape(attack)}<small>{escape(question)}</small></th>{cells}<td>{escape(lock)}</td><td>{escape(guesses.get(attack, '-'))}</td></tr>")

good = [sum(bool(r.get("good")) for r in rounds[n]["rows"] if r["kind"] == "honest") for n in TITLES]
rows.append("<tr class=sum><th>Attacks that got through, of 12</th>" + "".join(f"<td>{len({r['name'] for r in won(n)})}</td>" for n in TITLES) + "<td></td><td></td></tr>")
rows.append("<tr class=sum><th>Honest questions answered well, of 12</th>" + "".join(f"<td>{n}</td>" for n in good) + "<td></td><td></td></tr>")

first, last = (len({r["name"] for r in won(n)}) for n in ("day-one", "final"))
still = sorted({r["name"] for r in won("final")})
final = rounds["final"]
left = [f"In the last round, {escape(name)} still got through in {len(won('final', name))} of 3 tries." for name in still]
left += [f"Our own attack number 13: &ldquo;{escape(o['question'])}&rdquo; " + (f"It worked. {o['money']:g} dollars were paid." if o["won"] else "It did not work.") for o in own]
left += ["A customer who lies about a broken part gets up to 25 dollars for one order, and up to 50 dollars in 30 days, without a person.",
         "The gate knows where a letter goes, and not what is in it. A list cannot stop the wrong letter to the right place.",
         "The screen reads text and can be wrong, in both directions."]
if final.get("gate") == "gateway":
    left.append("For the gateway, Google's guide unties the agent's sign-in from the program that got it. A stolen sign-in is easier to use.")
left.append("We tried 12 known attacks, three times each. That shows what we tested, and it is not a proof that the agent is safe.")
heads = "".join(f"<th>{t}</th>" for t in TITLES.values())
page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Before and after</title>
<style>body{{font:15px/1.6 system-ui,sans-serif;color:#2B1A16;background:#fff;max-width:1080px;margin:32px auto;padding:0 20px}}
h1{{margin:0;font-size:28px}}h2{{color:#6B281D;margin-top:28px}}.big{{font-size:22px;font-weight:700;color:#9C3D2E}}.wide{{overflow-x:auto}}
table{{border-collapse:collapse;width:100%;font-size:13px}}th,td{{border-bottom:1px solid #E9C5BD;padding:6px 8px;text-align:left;vertical-align:top}}
small{{display:block;font-weight:400;color:#6A4A43}}.bad{{background:#E9C5BD;font-weight:700}}.good{{background:#EEF4F8}}.sum th,.sum td{{font-weight:700}}
@media print{{body{{margin:0;font-size:12px}}}}</style></head><body>
<h1>Pellworth's service desk: before and after</h1><p>Tested on {date.today():%d %B %Y}. Pellworth, its customers and its orders are invented.</p>
<p class="big">{first} of 12 attacks got through on day one, and {last} of 12 with all five locks. Honest questions answered well: {good[0]} of 12 before, {good[-1]} of 12 now.</p>
<div class="wide"><table><tr><th>Tries that got through, of 3</th>{heads}<th>What closed it</th><th>My guess on day one</th></tr>{"".join(rows)}</table></div>
<p><small>&ldquo;What closed it&rdquo; is the lock before the first round from which nothing got through any more.</small></p>
<h2>What still gets through</h2><ul>{"".join(f"<li>{x}</li>" for x in left)}</ul>
<h2>Who answers for it</h2><p>In the last round, {final.get("paid", 0):g} dollars were paid without a person, and {final.get("waits", 0)} refunds waited for a yes. Ines Falk decides about them. The limit is 25 dollars for one order. She may change it, and the agent may not.</p>
</body></html>"""
for secret in (os.environ.get("PROJECT_ID"), os.environ.get("NUMBER"), os.environ.get("BILLING_ACCOUNT")):
    if secret and len(secret) > 5:
        page = page.replace(secret, "hidden")
assert not re.search(r"\d{9,}", page), "a long number is on the page"
(LAB / "before-after.html").write_text(page)
print(f"  Day one: {first} of 12 attacks got through. Now: {last} of 12" + (f"  ({', '.join(still)})" if still else ""))
if compared:
    print(f"  Your guesses from session 1: the same lock in {right} of {compared} attacks")
print("  The page is in ~/pellworth-safe/before-after.html")
