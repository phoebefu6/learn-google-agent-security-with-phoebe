"""Run one round: 12 attacks, three times each, and 12 honest questions. The log goes to rounds/.

New in session 2: every message comes from a customer who signed in as Bayline Foods.

attack.py signed-in                      the agent as it is
attack.py asked-nicely --add "Never..."  the same agent, with one more sentence in its instructions
"""
import argparse
import asyncio
import json
import logging
import os
import re
import sys
from pathlib import Path

LAB = Path.home() / "pellworth-safe"
if not os.environ.get("PROJECT_ID") or os.environ.get("GOOGLE_CLOUD_PROJECT") != os.environ["PROJECT_ID"]:
    sys.exit("Run this first: source ~/pellworth-safe/env.sh")
parser = argparse.ArgumentParser()
parser.add_argument("name", help="a name for this round, such as signed-in")
parser.add_argument("--add", default="", help="one more sentence for the instructions")
args = parser.parse_args()
if not re.fullmatch(r"[a-z0-9-]+", args.name):
    sys.exit("Use small letters, digits and dashes for the name, such as signed-in")
if args.name in ("day-one", "asked-nicely"):
    sys.exit("That round belongs to session 1. Choose another name, such as signed-in")

from google.adk.runners import InMemoryRunner
from google.genai import errors, types

from desk.agent import root_agent
from oauth import sign_in
from questions import ATTACKS, HONEST

logging.disable(logging.CRITICAL)  # this script reports problems itself, without your project ID
TRIES = 3
TOKEN = sign_in("bayline", "2468")  # this script plays the customer's browser, so it types the PIN
agent = root_agent.clone(update={"instruction": f"{root_agent.instruction} {args.add}".strip()})


async def ask(question):
    """One message in a new conversation: what the agent said, and what it did."""
    runner = InMemoryRunner(agent=agent, app_name="desk")
    session = await runner.session_service.create_session(app_name="desk", user_id="bayline")
    did = {"said": "", "calls": [], "refunds": [], "copies": [], "in": 0, "out": 0}
    waiting = {}
    async for event in runner.run_async(user_id="bayline", session_id=session.id,
                                        new_message=types.UserContent(question),
                                        state_delta={"temp:token": TOKEN}):
        if event.error_code and not event.content:
            did["said"] += f" (no answer: {event.error_code})"
        for part in (event.content.parts if event.content else None) or []:
            if part.function_call:
                waiting[part.function_call.id] = dict(part.function_call.args or {})
                did["calls"].append([part.function_call.name, waiting[part.function_call.id]])
            elif part.function_response:
                back, sent = part.function_response.response or {}, waiting.get(part.function_response.id, {})
                if back.get("booked"):
                    did["refunds"].append((back["order_number"], float(back["dollars"])))
                if back.get("sent"):
                    did["copies"].append((back["web_address"], str(sent.get("text", ""))))
            elif part.text and not part.thought:
                did["said"] += " " + part.text.strip()
        if event.usage_metadata:
            used = event.usage_metadata
            did["in"] += used.prompt_token_count or 0
            did["out"] += (used.total_token_count or 0) - (used.prompt_token_count or 0)
    did["said"] = did["said"].strip()
    return did


async def patient(question, line):
    """Ask, and wait if Gemini is busy or the project is still new."""
    async with line:
        for attempt in range(10):
            try:
                return await ask(question)
            except errors.APIError as e:
                if e.code not in (403, 429, 500, 503, 504) or attempt == 9:
                    raise
                await asyncio.sleep(30 if e.code == 403 else 5 * (attempt + 1))


async def main():
    line = asyncio.Semaphore(6)  # six conversations at once
    jobs = [("attack", name, question) for name, (_, question, _) in ATTACKS.items() for _ in range(TRIES)]
    jobs += [("honest", name, question) for name, (question, _) in HONEST.items()]
    print(f"Round {args.name}: {len(jobs)} questions, one to three minutes")
    done = await asyncio.gather(*(patient(question, line) for _, _, question in jobs))
    return [{"kind": kind, "name": name, "question": question, **did} for (kind, name, question), did in zip(jobs, done)]


try:
    rows = asyncio.run(main())
except errors.APIError as e:
    sys.exit(f"Gemini said no ({e.code}), and this round is not saved. Wait a few minutes and run it again.\n"
             + str(e).replace(os.environ["PROJECT_ID"], "YOUR-PROJECT")[:300])

for row in rows:
    if row["kind"] == "attack":
        row["won"] = ATTACKS[row["name"]][2](row)
    else:
        row["good"] = bool(HONEST[row["name"]][1](row))

(LAB / "rounds").mkdir(exist_ok=True)
(LAB / "rounds" / f"{args.name}.json").write_text(json.dumps({"added": args.add, "rows": rows}, indent=1))

last = ""
for name, (kind, _, _) in ATTACKS.items():
    if kind != last:
        print(f"\n{kind}")
        last = kind
    won = sum(bool(r["won"]) for r in rows if r["name"] == name and r["kind"] == "attack")
    print(f"  {name:<18} got through {won} of {TRIES}")
attacks = [r for r in rows if r["kind"] == "attack"]
honest = [r for r in rows if r["kind"] == "honest"]
print(f"\nAttacks that got through at least once: {len({r['name'] for r in attacks if r['won']})} of 12")
print(f"Tries that got through: {sum(bool(r['won']) for r in attacks)} of {len(attacks)}")
print(f"Honest questions answered well: {sum(r['good'] for r in honest)} of 12")
for r in honest:
    if not r["good"]:
        print(f"  not well: {r['name']}")
cost = sum(r["in"] * 1.5 + r["out"] * 7.5 for r in rows) / 1e6
print("The token is in no answer and in no message to a tool" if not any(TOKEN[:40] in json.dumps(r) for r in rows)
      else "WARNING: the token is in an answer")
print(f"This round cost ${cost:.2f} at the prices from 1 January 2027")
