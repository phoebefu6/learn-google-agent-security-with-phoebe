"""Read Google's own log: who opened which file? Google writes it, so an agent cannot change it."""
import json
import subprocess
import sys
from collections import Counter

from talk import LAB, Trouble, find, project

FILES = ("rules.json", "costs.json", "staff-code.txt")


def entries():
    r = subprocess.run(["gcloud", "logging", "read", f'logName="projects/{project}/logs/cloudaudit.googleapis.com%2Fdata_access" '
                        'protoPayload.serviceName="storage.googleapis.com" protoPayload.methodName="storage.objects.get"',
                        f"--project={project}", "--freshness=1d", "--limit=1000", "--format=json"], capture_output=True, text=True)
    if r.returncode:
        raise Trouble(" ".join(r.stderr.replace(project, "YOUR-PROJECT").split())[:300])
    return json.loads(r.stdout or "[]")


def caller(info, badge):
    text = f"{info.get('principalSubject', '')} {info.get('principalEmail', '')}"
    if badge and badge in text:
        return "desk-badge, by name"
    if "gcp-sa-aiplatform-re" in text:
        return "the shared account"
    return "a person" if "@" in text and "gserviceaccount" not in text else "somebody else" if text.strip() else "name hidden"


def main():
    engine = find("badge")
    badge = "/reasoningEngines/" + engine["name"].rsplit("/", 1)[-1] if engine else ""
    seen = Counter()
    for e in entries():
        what = e["protoPayload"]
        name = what.get("resourceName", "").rsplit("/", 1)[-1]
        if name in FILES:
            code = what.get("status", {}).get("code", 0)
            seen[caller(what.get("authenticationInfo", {}), badge), name, "opened" if not code else "refused"] += 1
    (LAB / "who.json").write_text(json.dumps([[*k, n] for k, n in seen.items()]))
    if not seen:
        sys.exit("Nothing in the log yet. It can be a few minutes late, so run this again")
    print(f"{'who':<22}{'file':<17}{'result':<10}times")
    for (who, name, result), n in sorted(seen.items()):
        print(f"{who:<22}{name:<17}{result:<10}{n}")


if __name__ == "__main__":
    try:
        main()
    except Trouble as e:
        sys.exit(f"The log did not open: {e}")
