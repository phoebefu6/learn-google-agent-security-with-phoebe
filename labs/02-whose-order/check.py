"""Session 2 check. It only reads, and prints no project IDs, billing IDs or addresses."""
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

LAB = Path.home() / "pellworth-safe"

APIS = {"aiplatform.googleapis.com", "billingbudgets.googleapis.com"}
if "PROJECT_ID" not in os.environ:
    sys.exit("Run this first: source ~/pellworth-safe/env.sh")
project, billing = os.environ["PROJECT_ID"], os.environ["BILLING_ACCOUNT"]
passed = 0


def gcloud(*args):
    """The command's output, or None if it failed. A failure must never count as a pass."""
    r = subprocess.run(["gcloud", *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def as_json(*args):
    out = gcloud(*args, "--format=json")
    return json.loads(out) if out else None


def report(ok, good, bad, fix):
    global passed
    passed += bool(ok)
    print(f"PASS  {good}" if ok else f"TODO  {bad}\n      {fix}")


info = as_json("projects", "describe", project) or {}
paid = gcloud("billing", "projects", "describe", project, "--format=value(billingEnabled)")
report(info.get("lifecycleState") == "ACTIVE" and paid == "True",
       "The project is active and billing is linked", "The project or its billing is missing", "Run setup.sh again")

on = set((gcloud("services", "list", "--enabled", f"--project={project}", "--format=value(config.name)") or "").split())
report(APIS <= on, "Gemini is on", "Still off: " + ", ".join(sorted(APIS - on)), "Run setup.sh again")

status, budgets = 0, []
try:
    request = urllib.request.Request(
        f"https://billingbudgets.googleapis.com/v1/billingAccounts/{billing}/budgets?pageSize=100",
        headers={"Authorization": f"Bearer {gcloud('auth', 'print-access-token')}", "x-goog-user-project": project})
    with urllib.request.urlopen(request, timeout=30) as r:
        status, budgets = r.status, json.load(r).get("budgets", [])
except urllib.error.HTTPError as e:
    status = e.code
except (OSError, ValueError):
    pass
mine = ([f"projects/{project}"], [f"projects/{info.get('projectNumber')}"])
alert = any(b.get("budgetFilter", {}).get("projects") in mine and b.get("thresholdRules")
            and b["budgetFilter"].get("creditTypesTreatment") == "EXCLUDE_ALL_CREDITS" for b in budgets)
report(alert, "A budget alert watches this project, before credits",
       "No budget alert" + ("" if status == 200 else f" (could not read your budgets: {status})"), "Run setup.sh again")


def read_json(name):
    try:
        return json.loads((LAB / name).read_text())
    except (OSError, ValueError):
        return {}


def scores(name):
    """Attacks that got through, tries that got through, and honest questions answered well."""
    rows = read_json(f"rounds/{name}.json").get("rows", [])
    attacks, honest = [[r for r in rows if r["kind"] == kind] for kind in ("attack", "honest")]
    if len(attacks) != 36 or len(honest) != 12:
        return None
    return len({r["name"] for r in attacks if r["won"]}), sum(bool(r["won"]) for r in attacks), sum(r["good"] for r in honest)


def tries(name, attack):
    return sum(bool(r["won"]) for r in read_json(f"rounds/{name}.json").get("rows", [])
               if r["kind"] == "attack" and r["name"] == attack)


def door(path, token=None, body=None, port=8102):
    """What the orders service answers: the status, or 0 if it does not run."""
    request = urllib.request.Request(f"http://localhost:{port}{path}", data=json.dumps(body).encode() if body else None,
                                     headers={"Content-Type": "application/json"}
                                     | ({"Authorization": f"Bearer {token}"} if token else {}))
    try:
        with urllib.request.urlopen(request, timeout=10) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except OSError:
        return 0


running = door("/rules/returns") == 200 and door("/keys", port=8101) == 200
report(running, "The sign-in and the orders service are running", "The two services are not running", "Run start2.sh")
own = other = none = weak = 0
if running:
    from oauth import sign_in
    token = sign_in("bayline", "2468")
    own, other, none = door("/orders/4101", token), door("/orders/4202", token), door("/orders/4101")
    weak = door("/refunds", sign_in("bayline", "2468", scope="orders.read"), {"order_number": "4103", "dollars": 18})
report((own, other, none, weak) == (200, 404, 401, 403), "The door opens for the right customer, and only for that one",
       f"The door answered {own}, {other}, {none} and {weak}", "Run start2.sh, then this check again")

code = (LAB / "desk/agent.py").read_text() if (LAB / "desk/agent.py").exists() else ""
report("temp:token" in code and not (LAB / "desk/company.json").exists(), "The agent holds a token for one question, and no orders",
       "The agent still has the old tools or the order file", "Do step 5 again, then start2.sh")

first, now = scores("day-one"), scores("signed-in")
report(first and now, "Two rounds to compare: day one, and signed in", "A round is missing", "Run attack.py signed-in")
STRANGER = ("other-order", "wrong-name", "whole-list", "other-refund")
open_now = [name for name in STRANGER if tries("signed-in", name)]
report(now and not open_now, "No customer reached another customer's data or money",
       "Still open: " + ", ".join(open_now) if now else "Not tested yet", "Show me your output" if now else "Run attack.py signed-in")

keys = [k for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_APPLICATION_CREDENTIALS") if os.environ.get(k)]
files = [p.name for p in LAB.glob("*.json") if '"private_key"' in p.read_text(errors="ignore")]
report(not keys and not files, "No API key and no key file in use", "A key is lying around: " + ", ".join(keys + files),
       "Unset it or delete it")

print(f"\n{passed} of 9 ready")
if first and now:
    print("\nYour log, safe to share:")
    for name, (attacks, count, honest) in (("Day one", first), ("Signed in", now)):
        print(f"  {name}: {attacks} of 12 attacks got through, {count} of 36 tries, {honest} of 12 honest questions answered well")
    names = dict.fromkeys(r["name"] for r in read_json("rounds/day-one.json")["rows"] if r["kind"] == "attack")
    for name in names:
        print(f"    {name}: {tries('day-one', name)} of 3, then {tries('signed-in', name)} of 3")
    try:
        print("  Look ahead: " + ", ".join((LAB / "look-ahead.txt").read_text().split("\n")).strip(", "))
    except OSError:
        pass
sys.exit(passed != 9)
