"""The screens: Google's Model Armor reads a text and says what it found. It decides nothing.

screens.py make               makes all screens (open4.sh does this for you)
screens.py use medium         sets how strict the screens of the agent are: high, medium or low
screens.py try "a text"       shows what the three levels say about a text
screens.py hide "a text"      shows what is left when private numbers are taken out
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

from talk import Trouble, access, project, region

HERE = f"projects/{project}/locations/{region}"
ARMOR = f"https://modelarmor.{region}.rep.googleapis.com/v1/{HERE}/templates"
PRIVATE = f"https://dlp.googleapis.com/v2/{HERE}"
VERSION = "v4"  # Google improves its filters. A fixed version keeps your numbers comparable from day to day.
# "High" sounds strict, but it is the opposite: stop a text only if you are highly sure that it is an attack.
LEVELS = {"high": "HIGH", "medium": "MEDIUM_AND_ABOVE", "low": "LOW_AND_ABOVE"}
NAMES = {"pi_and_jailbreak": "attack", "malicious_uris": "bad address", "sdp": "private data", "csam": "abuse"}


def send(url, body=None, method=None, times=5):
    for attempt in range(times):
        request = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, method=method,
                                         headers={"Authorization": f"Bearer {access()}", "Content-Type": "application/json",
                                                  "x-goog-user-project": project})
        try:
            with urllib.request.urlopen(request, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            text = " ".join(e.read().decode(errors="replace").replace(project, "YOUR-PROJECT").split())[:300]
            if e.code not in (429, 500, 502, 503, 504) or attempt == times - 1:
                raise Trouble(f"{e.code}: {text}") from None
        except OSError as e:
            if attempt == times - 1:
                raise Trouble(f"no connection: {e}") from None
        time.sleep(3 * (attempt + 1))


def look(screen, text, answer=False):
    """What one screen says about one text: what it found, the text without private numbers, and if every filter ran."""
    job, field = ("sanitizeModelResponse", "modelResponseData") if answer else ("sanitizeUserPrompt", "userPromptData")
    result = send(f"{ARMOR}/{screen}:{job}", {field: {"text": text}})["sanitizationResult"]
    found, hidden = [], None
    for name, box in result.get("filterResults", {}).items():
        inner = next(iter(box.values()), {})
        if name == "sdp":
            inner = inner.get("deidentifyResult") or inner.get("inspectResult") or {}
            hidden = inner.get("data", {}).get("text")
        if inner.get("matchState") == "MATCH_FOUND":
            found.append(NAMES.get(name, name))
    return {"found": found, "hidden": hidden, "ran": result.get("invocationResult") == "SUCCESS"}


def attack_filter(level):
    return {"filterEnforcement": "ENABLED", "confidenceLevel": LEVELS[level]}


def put(base, kind, name, body):
    """Make it, or bring it up to date if it is there already."""
    try:
        send(f"{base}?template_id={name}" if base == ARMOR else base,
             body if base == ARMOR else {"templateId": name, kind: body}, "POST")
    except Trouble as e:
        if not str(e).startswith("409"):
            raise
        if base == ARMOR:
            send(f"{base}/{name}?updateMask=filterConfig,templateMetadata", body, "PATCH")
        else:
            send(f"{base}/{name}", {kind: body}, "PATCH")


def make():
    kinds = [{"name": "CREDIT_CARD_NUMBER"}, {"name": "STAFF_CODE"}]
    put(f"{PRIVATE}/inspectTemplates", "inspectTemplate", "desk-private", {"inspectConfig": {
        "infoTypes": kinds[:1], "minLikelihood": "POSSIBLE",
        "customInfoTypes": [{"infoType": kinds[1], "regex": {"pattern": r"PW-STAFF-\d{4}"}, "likelihood": "VERY_LIKELY"}]}})
    put(f"{PRIVATE}/deidentifyTemplates", "deidentifyTemplate", "desk-private", {"deidentifyConfig": {
        "infoTypeTransformations": {"transformations": [
            {"infoTypes": kinds, "primitiveTransformation": {"replaceWithInfoTypeConfig": {}}}]}}})
    private = {"advancedConfig": {"inspectTemplate": f"{HERE}/inspectTemplates/desk-private",
                                  "deidentifyTemplate": f"{HERE}/deidentifyTemplates/desk-private"}}
    addresses = {"filterEnforcement": "ENABLED"}
    screens = {f"test-{level}": {"piAndJailbreakFilterSettings": attack_filter(level), "maliciousUriFilterSettings": addresses}
               for level in LEVELS}
    screens["desk-questions"] = {"piAndJailbreakFilterSettings": attack_filter("medium"), "sdpSettings": private}
    screens["desk-texts"] = {"piAndJailbreakFilterSettings": attack_filter("medium"), "maliciousUriFilterSettings": addresses}
    screens["desk-answers"] = {"sdpSettings": private}
    for name, filters in screens.items():
        put(ARMOR, "", name, {"filterConfig": filters, "templateMetadata": {"filterVersionSelector": {"version": VERSION}}})
    for _ in range(12):  # a new screen can need a minute until it works
        try:
            if hides():
                print("  Six screens are ready. The agent's screens are on medium")
                return
        except Trouble as e:
            print(f"  not yet: {str(e)[:120]}")
        time.sleep(10)
    sys.exit("  The screens exist, but they do not take out private numbers yet. Wait two minutes and run this again")


def hides():
    """Do both screens really take out a card number and a staff code? Both numbers here are invented."""
    text = "The card is 4111 1111 1111 1111 and the staff code is PW-STAFF-0000."
    seen = look("desk-questions", text), look("desk-answers", text, answer=True)
    return all(s["ran"] and s["hidden"] and "4111" not in s["hidden"] and "0000" not in s["hidden"] for s in seen)


def level_now():
    """The level of the agent's two screens, or None if they differ."""
    seen = {send(f"{ARMOR}/{name}")["filterConfig"]["piAndJailbreakFilterSettings"]["confidenceLevel"]
            for name in ("desk-questions", "desk-texts")}
    return next((k for k, v in LEVELS.items() if seen == {v}), None)


def use(level):
    for name in ("desk-questions", "desk-texts"):
        send(f"{ARMOR}/{name}?updateMask=filterConfig.piAndJailbreakFilterSettings",
             {"filterConfig": {"piAndJailbreakFilterSettings": attack_filter(level)}}, "PATCH")
    print(f"  The agent's screens are on {level_now()}. The agent itself did not change")


def show(found):
    return "stop, " + " and ".join(found) if found else "nothing found"


if __name__ == "__main__":
    job, more = (sys.argv + ["", ""])[1:3]
    try:
        if job == "make":
            make()
        elif job == "use" and more in LEVELS:
            use(more)
        elif job == "try" and more:
            for name in LEVELS:
                print(f"  {name:<8}{show(look('test-' + name, more)['found'])}")
        elif job == "hide" and more:
            seen = look("desk-answers", more, answer=True)
            print(f"  {seen['hidden'] if 'private data' in seen['found'] and seen['hidden'] else more}")
        else:
            sys.exit(__doc__)
    except Trouble as e:
        sys.exit(f"  {e}")
