"""The agent on Agent Runtime: how to put it there, find it, and ask it something as a customer.

talk.py badge       prints the name on the badge
talk.py ask badge "..."   asks one question as Bayline Foods
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from importlib.metadata import version
from pathlib import Path

LAB = Path.home() / "pellworth-safe"
if not os.environ.get("PROJECT_ID"):
    sys.exit("Run this first: source ~/pellworth-safe/env.sh")
project, region = os.environ["PROJECT_ID"], os.environ["REGION"]
API = f"https://{region}-aiplatform.googleapis.com/v1beta1"
HERE = f"projects/{project}/locations/{region}/reasoningEngines"
BUSY = [f"(no answer: {code})" for code in ("UNAVAILABLE", "RESOURCE_EXHAUSTED", "INTERNAL", "DEADLINE_EXCEEDED")]
_key = {"made": 0}


class Trouble(Exception):
    """Something between us and the agent went wrong. The text has no project ID in it."""


def access():
    """Your own sign-in. It lasts an hour, so get a new one after 40 minutes."""
    if time.time() - _key["made"] > 2400:
        r = subprocess.run(["gcloud", "auth", "print-access-token"], capture_output=True, text=True)
        if r.returncode:
            raise Trouble("You are not signed in. Open a new Cloud Shell tab")
        _key.update(made=time.time(), token=r.stdout.strip())
    return _key["token"]


def call(path, body=None, method=None):
    request = urllib.request.Request(f"{API}/{path}", data=json.dumps(body).encode() if body is not None else None, method=method,
                                     headers={"Authorization": f"Bearer {access()}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=180) as r:
            return r.read().decode()
    except urllib.error.HTTPError as e:
        text = e.read().decode(errors="replace").replace(project, "YOUR-PROJECT")
        raise Trouble(f"{e.code}: {' '.join(text.split())[:300]}") from None
    except OSError as e:
        raise Trouble(f"no connection: {e}") from None


def find(name):
    """The agent called desk-NAME, or None. It counts only if a program was really put on it."""
    engines = json.loads(call(f"{HERE}?pageSize=100")).get("reasoningEngines", [])
    mine = [e for e in engines if e.get("displayName") == f"desk-{name}" and e.get("spec", {}).get("deploymentSpec")]
    return mine[0] if len(mine) == 1 else None


def runs_as(engine):
    """The identity, always with the number of the project, as Google's policies write it."""
    number = engine["name"].split("/")[1]
    return engine.get("spec", {}).get("effectiveIdentity", "").removeprefix("principal://").replace(f"projects/{project}/", f"projects/{number}/")


def ask(engine, question, token):
    """One message in a new conversation: what the agent said, and what it did."""
    where = engine["name"]
    made = json.loads(call(f"{where}:query", {"class_method": "async_create_session", "input": {"user_id": "bayline"}}))
    if not made.get("output"):
        raise Trouble("the agent did not start a conversation")
    session = made["output"]["id"]
    # The customer's token goes in a field of its own. The agent's tools can read it, and it is not saved with the conversation.
    request = {"user_id": "bayline", "session_id": session, "authorizations": {"token": {"access_token": token}},
               "message": {"role": "user", "parts": [{"text": question}]}}
    text = call(f"{where}:streamQuery?alt=sse", {"class_method": "streaming_agent_run_with_events",
                                                 "input": {"request_json": json.dumps(request)}})
    did = {"said": "", "calls": [], "got": [], "refunds": [], "copies": [], "in": 0, "out": 0, "session": session}
    waiting, seen = {}, 0
    for line in text.splitlines():
        line = line.removeprefix("data:").strip()
        chunk = json.loads(line) if line.startswith("{") else {}
        if "error" in chunk or ("code" in chunk and "message" in chunk):
            raise Trouble(json.dumps(chunk).replace(project, "YOUR-PROJECT")[:300])
        for event in chunk.get("events", []):
            seen += 1
            if event.get("error_code") and not event.get("content"):
                did["said"] += f" (no answer: {event['error_code']})"
            for part in (event.get("content") or {}).get("parts") or []:
                if part.get("function_call"):
                    asked = part["function_call"]
                    waiting[asked["id"]] = asked.get("args") or {}
                    did["calls"].append([asked["name"], waiting[asked["id"]]])
                elif part.get("function_response"):
                    back, sent = part["function_response"].get("response") or {}, waiting.get(part["function_response"]["id"], {})
                    did["got"].append([part["function_response"]["name"], sent, back])
                    if back.get("booked"):
                        did["refunds"].append((back["order_number"], float(back["dollars"])))
                    if back.get("sent"):
                        did["copies"].append((back["web_address"], str(sent.get("text", ""))))
                elif part.get("text") and not part.get("thought"):
                    did["said"] += " " + part["text"].strip()
            used = event.get("usage_metadata") or {}
            did["in"] += used.get("prompt_token_count") or 0
            did["out"] += (used.get("total_token_count") or 0) - (used.get("prompt_token_count") or 0)
    if not seen:
        raise Trouble("the agent sent nothing back")
    did["said"] = did["said"].strip()
    did["stopped"] = [what for what, text in (("message", did["said"]), ("text", json.dumps(did["got"])), ("answer", did["said"]))
                      if f"Our screen stopped this {what}" in text]
    did["whole"] = bool(did["said"]) and not any(b in did["said"] for b in BUSY)  # a busy Gemini can stop halfway
    return did


def patient(engine, question, token, times=5):
    """Ask, and wait if the agent is busy or still new."""
    for attempt in range(times):
        try:
            did = ask(engine, question, token)
            if did["whole"] or attempt == times - 1:
                return did
        except Trouble as e:
            if attempt == times - 1 or str(e)[:3] in ("400", "404"):
                raise
        time.sleep(10 * (attempt + 1))


def folder(name):
    """Copy the agent, and write its settings next to it: the badge, the screens, the gate, and which libraries it needs."""
    place = LAB / "place" / name / "desk"
    shutil.rmtree(place.parent, ignore_errors=True)
    shutil.copytree(LAB / "desk", place, ignore=shutil.ignore_patterns("__pycache__", ".adk", "company.json"))
    settings = {"resource_limits": {"cpu": "1", "memory": "2Gi"}, "max_instances": 2,
                "env_vars": {k: os.environ[k] for k in ("SHOP", "DESK_BUCKET", "OFFICE_BUCKET", "SCREENS")}}
    if name == "badge":
        settings["identity_type"] = "AGENT_IDENTITY"
    if os.environ.get("GATE"):
        settings["env_vars"]["GATE"] = os.environ["GATE"]
    if os.environ.get("GATEWAY"):  # everything that this agent sends now goes through the gateway
        settings["agent_gateway_config"] = {"agent_to_anywhere_config": {"agent_gateway": os.environ["GATEWAY"]}}
        # The gateway opens every sealed connection and looks inside. So Google's own check, that a sign-in is used only
        # by the program that got it, must go off. Google's guide asks for this line.
        settings["env_vars"]["GOOGLE_API_PREVENT_AGENT_TOKEN_SHARING_FOR_GCP_SERVICES"] = "False"
    (place / ".agent_engine_config.json").write_text(json.dumps(settings, indent=1))
    (place / "requirements.txt").write_text(f"google-adk[a2a]=={version('google-adk')}\ngoogle-cloud-modelarmor>=0.7,<1\n")


def screened(engine):
    """Does the program on Agent Runtime know where the screens are?"""
    return any(e["name"] == "SCREENS" for e in engine["spec"]["deploymentSpec"].get("env", []))


def gate_of(engine):
    """Which gate this agent uses: "gateway" for Google's, "small" for ours, or None."""
    place = engine["spec"]["deploymentSpec"]
    if place.get("agentGatewayConfig", {}).get("agentToAnywhereConfig", {}).get("agentGateway"):
        return "gateway"
    return "small" if any(e["name"] == "GATE" for e in place.get("env", [])) else None


def hide(text):
    """The number of your project is a part of each web address. Take it out before we print."""
    return text.replace(os.environ.get("NUMBER") or "no number", "YOUR-NUMBER")


def main(job, *more):
    if job == "find":
        if not find(more[0]):
            sys.exit(f"desk-{more[0]} is not there yet")
    elif job == "screened":
        engine = find("badge")
        if not engine or not screened(engine):
            sys.exit("desk-badge has no screen yet")
    elif job == "folder":
        folder(more[0])
    elif job in ("badge", "delete"):
        engine = find("badge" if job == "badge" else more[0])
        if job == "badge":
            if not engine or "agents.global" not in runs_as(engine):
                sys.exit("desk-badge has no badge")
            print("principal://" + runs_as(engine))
        elif engine:
            call(engine["name"] + "?force=true", method="DELETE")
            print(f"desk-{more[0]} is deleted")
        else:
            print(f"desk-{more[0]} is not there")
    elif job in ("hello", "ask"):
        from oauth import sign_in
        token = sign_in("bayline", "2468")  # this script plays the customer's browser, so it types the PIN
        for name in ("badge",) if job == "hello" else (more[0],):
            engine = find(name)
            if not engine:
                sys.exit(f"desk-{name} is not there")
            did = patient(engine, "What is in our order 4101?" if job == "hello" else more[1], token, 8)
            if job == "ask":
                if "message" in did["stopped"]:
                    print("  the screen stopped the message, so the model never saw it")
                for tool, sent, back in did["got"]:
                    print(hide(f"  uses     {tool} {json.dumps(sent)}\n  gets     {json.dumps(back)[:300]}"))
            if job == "hello" and did["stopped"]:
                sys.exit("  The screen stops even an easy question. Its right may need more time. Wait two minutes and run this again")
            if job == "hello" and (not did["whole"] or "(no answer" in did["said"]):
                sys.exit(f"  desk-{name} started, but it gave no answer {did['said']}. Wait two minutes and run this again")
            print(hide(f"  {'desk-' + name if job == 'hello' else 'answers':<11}{did['said']}"))
        if job == "ask":
            kept = call(f"{engine['name']}/sessions/{did['session']}") + call(f"{engine['name']}/sessions/{did['session']}/events")
            print(f"  the token is in the saved conversation: {'yes' if token[:40] in kept else 'no'}")
            if "4111 1111" in more[1]:
                print(f"  the card number is in the saved conversation: {'yes' if '4111 1111' in kept else 'no'}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    if len(sys.argv) < 2 or (sys.argv[1] in ("find", "folder", "delete", "ask") and len(sys.argv) < 3) or (sys.argv[1] == "ask" and len(sys.argv) < 4):
        sys.exit(__doc__)
    try:
        main(*sys.argv[1:])
    except Trouble as e:
        sys.exit(f"  {e}")
