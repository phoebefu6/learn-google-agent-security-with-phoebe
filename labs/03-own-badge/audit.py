"""Ask Google to write down who reads a file in this project. It adds one entry to the project's policy and keeps the rest."""
import json
import os
import subprocess
import sys
import tempfile

project, SERVICE = os.environ["PROJECT_ID"], "storage.googleapis.com"


def gcloud(*args):
    r = subprocess.run(["gcloud", *args], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr)
    return r.stdout


policy = json.loads(gcloud("projects", "get-iam-policy", project, "--format=json"))
configs = policy.setdefault("auditConfigs", [])
ours = next((c for c in configs if c["service"] == SERVICE), None)
if not ours:
    ours = {"service": SERVICE, "auditLogConfigs": []}
    configs.append(ours)
if any(c["logType"] == "DATA_READ" for c in ours["auditLogConfigs"]):
    sys.exit(0)
ours["auditLogConfigs"].append({"logType": "DATA_READ"})
with tempfile.NamedTemporaryFile("w", suffix=".json") as f:  # the policy has an etag, so Google refuses it if somebody was faster
    json.dump(policy, f)
    f.flush()
    gcloud("projects", "set-iam-policy", project, f.name, "--format=none")
