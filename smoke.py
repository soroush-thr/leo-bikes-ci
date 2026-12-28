"""Does the service work, seen from outside?      python smoke.py [address] [--commit abc1234]

The same file is used three times: on GitHub before an image is published, inside the box as its health check, and on the server.
Only the standard library: it must run everywhere.
"""
import json
import sys
import time
import urllib.request


def problems(address: str, commit: str = "") -> list[str]:
    with urllib.request.urlopen(address + "/forecast", timeout=5) as reply:
        answer = json.load(reply)
    bikes = {h["hour"]: h["bikes"] for h in answer["hours"]}
    found = []
    if commit and answer["commit"] != commit:
        found.append(f"this is version {answer['commit']}, not {commit}")
    if len(bikes) != 24:
        return found + [f"{len(bikes)} hours instead of 24"]
    if not all(0 <= b <= 2000 for b in bikes.values()):
        found.append(f"strange numbers: {min(bikes.values())} to {max(bikes.values())}")
    if bikes[8] < 3 * bikes[3]:
        found.append(f"08:00 should be much busier than 03:00, found {bikes[8]} and {bikes[3]}")
    return found


if __name__ == "__main__":
    words = sys.argv[1:]
    commit = words.pop(words.index("--commit") + 1) if "--commit" in words else ""
    address = next((w for w in words if w.startswith("http")), "http://127.0.0.1:8000")
    for second in range(30):                       # a service needs a moment to start
        try:
            found = problems(address, commit)
            break
        except OSError as error:
            found = [f"no answer: {error}"]
            time.sleep(1)
    print("smoke test:", "; ".join(found) or "ok")
    sys.exit(1 if found else 0)
