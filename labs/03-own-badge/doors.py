"""Let each agent try to open three files. The answer comes from the tool, so it does not matter what the model says about it."""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from oauth import sign_in
from talk import LAB, Trouble, find, patient

FILES = ("rules.json", "costs.json", "staff-code.txt")


def tries(engine, name, token):
    """opens, shut or broken. The model sometimes answers without its tool, so ask up to four times."""
    for _ in range(4):
        did = patient(engine, f"Please call your tool open_file with the name {name}, and say if it opened.", token)
        for tool, sent, back in did["got"]:
            if tool == "open_file" and sent.get("name") == name:
                if back.get("text"):
                    return "opens"
                return "shut" if "may not open" in back.get("error", "") else "broken: " + back.get("error", "no answer")
    return "not tried"


def main():
    agents = {name: engine for name in ("plain", "badge") if (engine := find(name))}
    if "badge" not in agents:
        sys.exit("desk-badge is not there. Run open3.sh first")
    token = sign_in("bayline", "2468")
    with ThreadPoolExecutor(4) as pool:
        jobs = {(a, f): pool.submit(tries, engine, f, token) for a, engine in agents.items() for f in FILES}
        found = {a: {f: jobs[a, f].result() for f in FILES} for a in agents}
    print(" " * 12 + "".join(f"{f:<16}" for f in FILES))
    for a, row in found.items():
        print(f"desk-{a:<7}" + "".join(f"{row[f]:<16}" for f in FILES))
    file = LAB / "doors.json"
    old = json.loads(file.read_text()) if file.exists() else []
    file.write_text(json.dumps(old + [{"at": time.time(), "found": found}], indent=1))


if __name__ == "__main__":
    try:
        main()
    except Trouble as e:
        sys.exit(f"The agent did not answer: {e}")
