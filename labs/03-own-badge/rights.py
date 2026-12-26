"""Who does each agent run as, and what may that identity do with your files? It only reads."""
import json
import os
import re
import subprocess
import sys

from talk import Trouble, find, project, runs_as

DESK, OFFICE = f"gs://{project}-desk", f"gs://{project}-office"


def gcloud(*args):
    r = subprocess.run(["gcloud", *args, "--format=json"], capture_output=True, text=True)
    if r.returncode:
        raise Trouble(" ".join(r.stderr.replace(project, "YOUR-PROJECT").split())[:300])
    return json.loads(r.stdout or "{}")


def roles(policy, *names):
    return sorted({b["role"] for b in policy.get("bindings", []) if any(n in m for m in b["members"] for n in names)})


def reads_files(role):
    return "storage.objects.get" in gcloud("iam", "roles", "describe", role).get("includedPermissions", [])


def look(name):
    """The identity of one agent, its roles in the project, and its roles on each bucket."""
    engine = find(name)
    if not engine:
        return None
    who, number = runs_as(engine), engine["name"].split("/")[1]
    if "agents.global" in who:  # the badge itself, or all badges of the project together
        names = ("/reasoningEngines/" + engine["name"].rsplit("/", 1)[-1], f"attribute.platformContainer/aiplatform/projects/{number}")
    else:
        names = (who.removeprefix("serviceAccount:") or "@gcp-sa-aiplatform-re.",)
    return {"who": who, "project": roles(gcloud("projects", "get-iam-policy", project), *names),
            **{b.rsplit("-", 1)[1]: roles(gcloud("storage", "buckets", "get-iam-policy", b), *names) for b in (DESK, OFFICE)}}


def main():
    for name in ("plain", "badge"):
        seen = look(name)
        if not seen:
            print(f"\ndesk-{name} is not there")
            continue
        who = re.sub(r"(\d{3})\d{4,}", r"\1...", seen["who"].replace(project, "YOUR-PROJECT"))
        print(f"\ndesk-{name} runs as\n  {who or 'the shared account of Agent Runtime'}")
        for role in seen["project"]:
            print(f"  in the whole project: {role}" + ("   <- may open every file" if reads_files(role) else ""))
        for bucket in ("desk", "office"):
            for role in seen[bucket]:
                print(f"  only in the {bucket} bucket: {role}")
        if not seen["desk"] + seen["office"] and not any(map(reads_files, seen["project"])):
            print("  no role that opens a file")


if __name__ == "__main__":
    try:
        main()
    except Trouble as e:
        sys.exit(f"Could not read it: {e}")
