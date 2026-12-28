"""The three steps from data to model. Each one stops with exit code 1 if the answer is no: that is all a robot needs to know.

python steps.py check | rehearse | train
"""
import json
import sys

import yaml

from bike_model import HERE, before, fit, load_hours
from loop_kit import check_data, gate, rehearse, write_card

TODAY = str(yaml.safe_load((HERE / "params.yaml").read_text(encoding="utf-8"))["today"])


def save(path: str, content) -> None:
    file = HERE / path
    file.parent.mkdir(exist_ok=True)
    file.write_text(content if isinstance(content, str) else json.dumps(content, indent=1) + "\n", encoding="utf-8", newline="\n")


def check(hours):
    if problems := check_data(hours, TODAY):
        sys.exit("data: " + "; ".join(problems))
    print(f"data ok, {len(hours)} rows")


def rehearsal(hours):
    score = rehearse(hours, TODAY)
    save("reports/score.json", score)
    print(f"error {score['error']:.1%}, 'same hour last week' {score['last_week_rule']:.1%}")
    if reasons := gate(score):
        sys.exit("gate: " + "; ".join(reasons))


def train(hours):
    score = json.loads((HERE / "reports/score.json").read_text(encoding="utf-8"))
    save("model/model.txt", fit(hours).model_to_string())
    save("model/card.json", write_card(hours, TODAY, score))
    print("model/model.txt and model/card.json are ready")


if __name__ == "__main__":
    {"check": check, "rehearse": rehearsal, "train": train}[sys.argv[1]](before(load_hours(), TODAY))
