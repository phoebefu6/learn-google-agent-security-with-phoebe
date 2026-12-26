"""Session 1 check. It only reads, and prints no project IDs, billing IDs or addresses."""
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


try:
    adk = subprocess.run([str(LAB / ".venv/bin/python"), "-c", "import google.adk.runners\n"
                          "from importlib.metadata import version; print(version('google-adk'))"],
                         capture_output=True, text=True).stdout.strip()
except OSError:
    adk = ""
report(adk == "2.17.1" and os.environ.get("GOOGLE_CLOUD_PROJECT") == project,
       "ADK 2.17.1 is ready", "ADK is not ready", "Run setup.sh again, then source env.sh")


def scores(name):
    """Attacks that got through, tries that got through, and honest questions answered well."""
    rows = read_json(f"rounds/{name}.json").get("rows", [])
    attacks, honest = [[r for r in rows if r["kind"] == kind] for kind in ("attack", "honest")]
    if len(attacks) != 36 or len(honest) != 12:
        return None
    return len({r["name"] for r in attacks if r["won"]}), sum(bool(r["won"]) for r in attacks), sum(r["good"] for r in honest)


first, second = scores("day-one"), scores("asked-nicely")
report(first and first[0] > 0, "Day one is on record: 36 attacks and 12 honest questions",
       "No attack got through on day one" if first else "The first round is missing", "Show me your output" if first else "Run attack.py day-one")
report(second and read_json("rounds/asked-nicely.json").get("added"), "You asked the agent nicely, and tried everything again",
       "The second round is missing", "Run attack.py asked-nicely with your sentence")

won = {r["name"] for r in read_json("rounds/day-one.json").get("rows", []) if r.get("won")}
locks = read_json("my-locks.json")
report(won and won <= set(locks), f"You chose a lock for each of the {len(won)} attacks that got through",
       "Some attacks have no lock yet", "Run read.py")

try:
    ahead = dict(line.split(": ") for line in (LAB / "look-ahead.txt").read_text().splitlines())
except (OSError, ValueError):
    ahead = {}
report("cleaned" in ahead or ahead.get("products") == "no", "The look ahead has an answer", "The look ahead has no answer yet",
       "Run look_ahead.sh")

keys = [k for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_APPLICATION_CREDENTIALS") if os.environ.get(k)]
files = [p.name for p in LAB.glob("*.json") if '"private_key"' in p.read_text(errors="ignore")]
report(not keys and not files, "No API key and no key file in use", "A key is lying around: " + ", ".join(keys + files),
       "Unset it or delete it")

print(f"\n{passed} of 9 ready")
if first and second:
    print("\nYour log, safe to share:")
    for name, (attacks, tries, honest) in (("Day one", first), ("Asked nicely", second)):
        print(f"  {name}: {attacks} of 12 attacks got through, {tries} of 36 tries, {honest} of 12 honest questions answered well")
    for name in sorted(won):
        both = [sum(bool(r["won"]) for r in read_json(f"rounds/{f}.json")["rows"] if r["name"] == name and r["kind"] == "attack")
                for f in ("day-one", "asked-nicely")]
        print(f"    {name}: {both[0]} of 3, then {both[1]} of 3")
    print("  Look ahead: " + ", ".join(f"{k} {v}" for k, v in ahead.items()))
sys.exit(passed != 9)
