"""Is the model of this change worse than the model of main?      python compare.py main

`main` is a folder with the code of the main branch. Both versions train on the same rows, on the same computer, and forecast the
same three periods of four weeks. The answer goes to the screen and, on GitHub, to the summary page of the run.
"""
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from bike_model import HERE, WEEK
from steps import TODAY

ALLOWED = 0.01                 # one more wrong bike for every 100 rented: below that, it may be chance
DAYS = [f"{pd.Timestamp(TODAY) - k * 4 * WEEK:%Y-%m-%d}" for k in (2, 1, 0)]
QUESTION = ("import json, sys; from bike_model import before, load_hours; from loop_kit import rehearse; hours = load_hours(); "
            "print(json.dumps([rehearse(before(hours, day), day)['error'] for day in sys.argv[1:]]))")


def errors(folder: Path) -> list[float]:
    """Asked in a new process: two versions of bike_model.py cannot live in one Python."""
    done = subprocess.run([sys.executable, "-c", QUESTION, *DAYS], cwd=folder, capture_output=True, text=True)
    if done.returncode:
        sys.exit(f"{folder}:\n{done.stderr[-1500:]}")
    return json.loads(done.stdout.splitlines()[-1])


def main(folder: str) -> None:
    other = Path(folder).resolve()
    if other != HERE:
        (other / "data").mkdir(exist_ok=True)
        shutil.copy(HERE / "data" / "bike_hour.csv", other / "data")           # the same rows for both
    with ThreadPoolExecutor() as pool:                                         # both at the same time
        live, new = pool.map(errors, (other, HERE))
    average = [sum(e) / len(e) for e in (live, new)]
    worse = average[1] - average[0]
    lines = ["| four weeks before | main | this change |", "|---|---|---|"]
    lines += [f"| {day} | {a:.1%} | {b:.1%} |" for day, a, b in zip(DAYS, live, new)]
    lines += [f"| **average error** | **{average[0]:.1%}** | **{average[1]:.1%}** |", "",
              f"**{'Worse' if worse > ALLOWED else 'OK'}**: {worse * 100:+.1f} wrong bikes for every 100 rented (allowed: +{ALLOWED * 100:.0f})"]
    print("\n".join(lines))
    if "GITHUB_STEP_SUMMARY" in os.environ:
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as page:
            page.write("## Is the model worse?\n\n" + "\n".join(lines) + "\n")
    if worse > ALLOWED:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1])
