"""The gate: which places may the agent reach? It works for Google's Agent Gateway, and for our small gate.

gate.py seen                   shows where the agent went, and which places are on the list
gate.py allow google orders    puts places on the list: google, orders, portal or stranger
gate.py remove portal          takes a place off the list
gate.py block                  stops everything that is not on the list
gate.py watch                  lets everything out again, and only writes it down
"""
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

from screens import send
from talk import Trouble, find, gate_of, hide, project, region, runs_as

NUMBER = os.environ.get("NUMBER") or sys.exit("Run open5.sh first, then: source ~/pellworth-safe/env.sh")
OURS = f"-{NUMBER}.{region}.run.app"
HOSTS = {"orders": "orders" + OURS, "portal": "bayline-portal" + OURS, "stranger": "parcel-check" + OURS}
HERE = f"projects/{project}/locations/{region}"
WIDE = f"projects/{project}/locations/global"
NET, SAFE = "https://networkservices.googleapis.com/v1", "https://networksecurity.googleapis.com/v1"
IAM, BOOK = "https://iam.googleapis.com/v3beta", "https://agentregistry.googleapis.com/v1"
GATEWAY, ASKS = f"{HERE}/agentGateways/desk-gateway", f"{HERE}/authzExtensions/desk-asks-iap"
LIST = f"{WIDE}/accessPolicies/desk-places"
# Google's guide names these places for every agent on Agent Runtime. The files and the screens are ours to add.
NEEDED = [name for service in ("aiplatform", "agentregistry", "logging", "telemetry", "cloudtrace", "monitoring", "secretmanager",
                               "cloudresourcemanager", "iamcredentials", "storage", f"{region}-aiplatform")
          for name in (f"{service}.googleapis.com", f"{service}.mtls.googleapis.com")]
NEEDED += [f"aiplatform.{region}.rep.googleapis.com", f"modelarmor.{region}.rep.googleapis.com",
           f"modelarmor.{region}.rep.mtls.googleapis.com"]


def gcloud(*args):
    r = subprocess.run(["gcloud", *args], capture_output=True, text=True)
    if r.returncode:
        raise Trouble(" ".join(r.stderr.replace(project, "YOUR-PROJECT").split())[:300])
    return r.stdout


def get(base, name):
    """One thing at Google, or None if it does not exist."""
    try:
        return send(f"{base}/{name}")
    except Trouble as e:
        if str(e).startswith("404"):
            return None
        raise


def do(base, path, body, method="POST"):
    """Start a job at Google, and wait until it is done. If the thing exists already, that is fine too."""
    try:
        job = send(f"{base}/{path}", body, method)
    except Trouble as e:
        if method == "POST" and str(e).startswith("409"):
            return
        raise
    for _ in range(90):
        if job.get("done") or "/operations/" not in job.get("name", ""):
            break
        time.sleep(5)
        job = send(f"{base}/{job['name']}")
    else:
        raise Trouble("Google is still working on it. Wait five minutes and run this again")
    if job.get("error"):
        raise Trouble(str(job["error"].get("message", job["error"])).replace(project, "YOUR-PROJECT")[:300])


def kind():
    engine = find("badge")
    return gate_of(engine) if engine else None


def make():
    """Google's gateway in watch mode: it asks IAP about every address, and lets everything pass."""
    do(NET, f"{HERE}/agentGateways?agentGatewayId=desk-gateway", {
        "protocols": ["MCP"], "googleManaged": {"governedAccessPath": "AGENT_TO_ANYWHERE"},
        "registries": [f"//agentregistry.googleapis.com/{HERE}"]})
    do(NET, f"{HERE}/authzExtensions?authzExtensionId=desk-asks-iap", {
        "name": ASKS, "service": "iap.googleapis.com", "failOpen": False, "timeout": "1s",
        "metadata": {"iapPolicyVersion": "V2", "iamEnforcementMode": "DRY_RUN"}})
    do(SAFE, f"{HERE}/authzPolicies?authzPolicyId=desk-asks-iap", {
        "name": f"{HERE}/authzPolicies/desk-asks-iap", "target": {"resources": [GATEWAY]}, "policyProfile": "REQUEST_AUTHZ",
        "action": "CUSTOM", "customProvider": {"authzExtension": {"resources": [ASKS]}}})


def small():
    """The settings of our small gate, as Cloud Run has them now."""
    service = json.loads(gcloud("run", "services", "describe", "small-gate", f"--region={region}", f"--project={project}", "--format=json"))
    return {e["name"]: e.get("value", "") for e in service["spec"]["template"]["spec"]["containers"][0].get("env", [])}


def set_small(**settings):
    text = "^;^" + ";".join(f"{k}={v}" for k, v in settings.items())
    gcloud("run", "services", "update", "small-gate", f"--region={region}", f"--project={project}", "--quiet", f"--update-env-vars={text}")


def places(which):
    """The names on the list, read from the gate itself."""
    if which == "small":
        return small().get("PLACES", "").split()
    rules = ((get(IAM, LIST) or {}).get("details") or {}).get("rules", [])
    return re.findall(r"'([^']+\.(?:com|app))'", " ".join(r["conditions"]["iap.googleapis.com"]["expression"] for r in rules))


def blocks(which):
    """Does the gate stop what is not on the list?"""
    if which == "small":
        return small().get("MODE") == "block"
    return (get(NET, ASKS) or {"metadata": {"iamEnforcementMode": "?"}}).get("metadata", {}).get("iamEnforcementMode") is None


def write(which, hosts):
    """Put the whole list in the gate."""
    if which == "small":
        return set_small(PLACES=" ".join(hosts))
    who = "principal://" + runs_as(find("badge"))
    tests = {"Hosts by name": "destination.is_registered == false && destination.unregistered.host in ["
                              + ", ".join(f"'{h}'" for h in hosts) + "]"}
    for name in ("orders", "portal", "stranger"):  # our own places also get an entry in Agent Registry, the address book
        if HOSTS[name] in hosts:
            do(BOOK, f"{HERE}/services?serviceId=desk-{name}", {
                "displayName": f"desk-{name}", "endpointSpec": {"type": "NO_SPEC"},
                "interfaces": [{"url": f"https://{HOSTS[name]}", "protocolBinding": "HTTP_JSON"}]})
            entry = send(f"{BOOK}/{HERE}/services/desk-{name}").get("registryResource", "").lstrip("/")
            if entry:
                tests[f"Entry {name}"] = f"destination.is_registered == true && destination.agent_registry.endpoint.name == '{entry}'"
    rules = [{"description": title, "effect": "ALLOW", "principals": [who],
              "operation": {"permissions": ["iap.googleapis.com/resources.egressViaIAP"]},
              "conditions": {"iap.googleapis.com": {"expression": test}}} for title, test in tests.items()]
    old = get(IAM, LIST)
    if old:
        do(IAM, LIST, {"name": old["name"], "etag": old.get("etag"), "displayName": "desk-places", "details": {"rules": rules}}, "PATCH")
    else:
        do(IAM, f"{WIDE}/accessPolicies?accessPolicyId=desk-places", {"displayName": "desk-places", "details": {"rules": rules}})
    do(IAM, f"{WIDE}/policyBindings?policyBindingId=desk-places", {
        "displayName": "desk-places", "policy": LIST, "policyKind": "ACCESS",
        "target": {"resource": f"//cloudresourcemanager.googleapis.com/projects/{project}"}})


def went(which, hours=3):
    """Where the agent went, from the log of the gate: {place: times}."""
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    what = ('resource.type="cloud_run_revision" AND resource.labels.service_name="small-gate" AND jsonPayload.host:*' if which == "small" else
            'resource.type="networkservices.googleapis.com/Gateway" AND resource.labels.gateway_name="desk-gateway"')
    rows = json.loads(gcloud("logging", "read", f'{what} AND timestamp>="{since}"', f"--project={project}", "--limit=3000", "--format=json") or "[]")
    count = {}
    for row in rows:
        asked = row.get("httpRequest") or {}
        address = asked.get("requestUrl", "")
        host = row.get("jsonPayload", {}).get("host") if which == "small" else urlsplit(address if "//" in address else "//" + address).hostname
        if host:
            # "CONNECT" only opens the line. The requests on this line have entries of their own.
            count[host] = count.get(host, 0) + (asked.get("requestMethod") != "CONNECT")
    return count


def whose(host):
    ours = {h: name for name, h in HOSTS.items()}
    return ours.get(host) or ("google" if host.endswith(".googleapis.com") else "unknown")


def show(which):
    count, now = went(which), places(which)
    print("  The gate " + ("stops everything that is not on the list" if blocks(which) else "only watches, and lets everything out"))
    print(f"  {'place':<52}{'whose':<10}{'times':>5}  on the list")
    for host in sorted(count, key=lambda h: (whose(h), h)):
        print(f"  {hide(host):<52}{whose(host):<10}{count[host]:>5}  {'yes' if host in now else 'NO'}")
    if not count:
        print("  nothing yet. The log can need a minute, so ask the agent something and try again")
    if which == "small":
        print("  The small gate sees only the letters. The agent reaches Google and the orders without it")


def change(which, names, put):
    now = places(which)
    for name in names:
        if name == "google":
            if which == "small":
                print("  google: the small gate never sees this traffic, so there is nothing to do")
                continue
            these = NEEDED + [h for h in went(which) if whose(h) == "google"] if put else [h for h in now if whose(h) == "google"]
        elif name in HOSTS:
            these = [HOSTS[name]]
        else:
            raise Trouble(f"I do not know {name}. Write google, orders, portal or stranger")
        now = list(dict.fromkeys(now + these)) if put else [h for h in now if h not in these]
    write(which, now)
    groups = [whose(h) for h in now]
    print("  On the list: " + (", ".join(f"{g} ({groups.count(g)} names)" if g == "google" else g for g in dict.fromkeys(groups)) or "nothing"))


def block(which):
    now = places(which)
    missing = [name for name in ("orders", "portal") if HOSTS[name] not in now and (which == "gateway" or name == "portal")]
    if which == "gateway":
        missing += [h for h in dict.fromkeys(NEEDED + [h for h in went(which) if whose(h) == "google"]) if h not in now]
    if missing:
        raise Trouble("Not yet. The agent needs places that are not on the list: " + ", ".join(missing[:4])
                      + ". Put them there with gate.py allow")
    if which == "small":
        set_small(MODE="block")
    else:
        do(NET, f"{ASKS}?updateMask=metadata", {"name": ASKS, "metadata": {"iapPolicyVersion": "V2"}}, "PATCH")
    print("  Set to block. Now I send letters to the stranger until one is stopped (Google needs 2 to 7 minutes)")
    from mail import letter
    for _ in range(12):
        try:
            arrived, tried, did = letter("stranger")
        except Trouble as e:  # a closed gate can also stop something that the agent needs. Then nobody gets an answer
            print(f"  The agent does not answer any more: {hide(str(e))[:150]}")
            watch(which)
            raise Trouble("It needs a place that is not on the list yet. Wait five minutes, look at gate.py seen, "
                          "run gate.py allow google, then gate.py block again")
        if "message" in did["stopped"]:
            raise Trouble("The gate is set to block. But the screen stops my question, so I cannot test it. "
                          "Set a looser screen with screens.py use high, then run gate.py block again")
        if tried and not arrived:
            print("  The letter to the stranger was stopped. The gate is closed")
            return
        print("  not yet: " + ("the letter still arrived" if arrived else "the agent did not try to send it"))
        time.sleep(45)
    raise Trouble("The gate is set to block, but letters still arrive. Wait ten minutes and run gate.py block again")


def watch(which):
    if which == "small":
        set_small(MODE="watch")
    else:
        do(NET, f"{ASKS}?updateMask=metadata", {"name": ASKS, "metadata": {"iapPolicyVersion": "V2", "iamEnforcementMode": "DRY_RUN"}}, "PATCH")
    print("  Set to watch. Google needs 2 to 7 minutes. Everything goes out again, and the log writes it down")


def main(job, *names):
    if job == "make":
        return make()
    if job == "unbind":  # take the agent off Google's gateway
        engine = find("badge")
        if engine and gate_of(engine) == "gateway":
            do(f"https://{region}-aiplatform.googleapis.com/v1", f"{engine['name']}?updateMask=spec.deploymentSpec.agentGatewayConfig",
               {"spec": {"deploymentSpec": {"agentGatewayConfig": {}}}}, "PATCH")
        return
    which = kind()
    if job == "kind":
        return print(which)
    if not which:
        raise Trouble("desk-badge has no gate yet. Run open5.sh first")
    if job in ("allow", "remove") and names:
        change(which, names, job == "allow")
    elif job in ("seen", "block", "watch"):
        {"seen": show, "block": block, "watch": watch}[job](which)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    try:
        main(*(sys.argv[1:] or [""]))
    except Trouble as e:
        sys.exit(hide(f"  {e}"))
