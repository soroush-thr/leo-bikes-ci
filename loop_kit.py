"""One turn of the model lifecycle, small enough to read: check the data, train, pass the gate, register, go live, watch, go back.

No server and no new library: the registry is a folder, the live model is one line in a file. The next chapters replace these
parts with real tools (MLflow, GitHub Actions, Prefect, a monitoring dashboard). The questions they answer stay the same.
"""
import hashlib
import json
import platform
from importlib.metadata import version
from pathlib import Path

import lightgbm as lgb
import pandas as pd

from bike_model import HERE, SETTINGS, WEEK, before, between, error_share, features, fit, forecast, same_hour_last_week

CODE = ["bike_model.py", "loop_kit.py"]
ALARM = 1.5                 # a week with 1.5 times the promised error rings the bell


# ---- 1. is this data fit for training? ------------------------------------------------------------------------------------
def check_data(hours: pd.DataFrame, today) -> list[str]:
    """Problems in the last four weeks, in plain words. An empty list means: go on."""
    today, problems = pd.Timestamp(today), []
    new = between(hours, today - 4 * WEEK, today)
    for column in ["temp", "atemp", "hum", "windspeed"]:
        if not new[column].between(0, 1).all():
            problems.append(f"{column} should be between 0 and 1, found {new[column].min():.1f} to {new[column].max():.1f}")
    days = new.groupby("dteday").size().reindex(pd.date_range(today - 4 * WEEK, today - WEEK / 7), fill_value=0)
    if (days < 20).any():
        problems.append(f"{(days < 20).sum()} days have fewer than 20 hours, the first is {days[days < 20].index[0]:%Y-%m-%d}")
    old = between(hours, today - 8 * WEEK, today - 4 * WEEK)["cnt"].mean()
    for k in range(4, 0, -1):
        week = between(hours, today - k * WEEK, today - (k - 1) * WEEK)["cnt"].mean()
        if week < 0.6 * old:
            problems.append(f"week of {today - k * WEEK:%Y-%m-%d}: {week:.0f} rentals an hour, the month before had {old:.0f}")
    return problems


# ---- 2. is the new model good enough? -------------------------------------------------------------------------------------
def rehearse(hours: pd.DataFrame, today) -> dict:
    """Train without the last four weeks, then forecast them. This is the error we may promise."""
    today = pd.Timestamp(today)
    last = between(hours, today - 4 * WEEK, today)
    model = fit(before(hours, today - 4 * WEEK))
    return {"error": round(error_share(last["cnt"], forecast(model, last)), 3),
            "last_week_rule": round(error_share(last["cnt"], same_hour_last_week(hours, last)), 3)}


def gate(score: dict) -> list[str]:
    """Reasons to say no."""
    return [] if score["error"] < score["last_week_rule"] else [f"error {score['error']:.0%}, but 'same hour last week' has {score['last_week_rule']:.0%}"]


# ---- 3. what exactly did we make? -----------------------------------------------------------------------------------------
def data_print(hours: pd.DataFrame) -> str:
    """A fingerprint of the rows themselves: change one number and it changes."""
    return hashlib.sha256(hours.to_csv(index=False, lineterminator="\n").encode()).hexdigest()[:12]


def code_print() -> str:
    text = "".join((HERE / name).read_text(encoding="utf-8") for name in CODE)          # read_text makes line ends equal on every system
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def write_card(hours: pd.DataFrame, today, score: dict) -> dict:
    """Everything a stranger needs to make this model again."""
    return {"knows_until": f"{pd.Timestamp(today):%Y-%m-%d}", "rows": len(hours), "data": data_print(hours), "code": code_print(),
            "settings": SETTINGS, "python": platform.python_version(), "versions": {n: version(n) for n in ["lightgbm", "pandas"]}, "score": score}


# ---- 4. the shelf ---------------------------------------------------------------------------------------------------------
class Registry:
    """A folder with every model we ever made, and one file that says which of them is live."""

    def __init__(self, folder):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.log = self.folder / "live.jsonl"          # one line for every change; the last line is the live model

    def versions(self) -> list[str]:
        return sorted(p.name for p in self.folder.glob("v*") if p.is_dir())

    def add(self, model: lgb.Booster, card: dict) -> str:
        name = f"v{len(self.versions()) + 1:03d}"
        (self.folder / name).mkdir()
        (self.folder / name / "model.txt").write_text(model.model_to_string(), encoding="utf-8", newline="\n")
        (self.folder / name / "card.json").write_text(json.dumps(card, indent=2), encoding="utf-8")
        return name

    def card(self, name: str) -> dict:
        return json.loads((self.folder / name / "card.json").read_text(encoding="utf-8"))

    def model(self, name: str) -> lgb.Booster:
        return lgb.Booster(model_str=(self.folder / name / "model.txt").read_text(encoding="utf-8"))

    def history(self) -> list[dict]:
        return [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines()] if self.log.exists() else []

    def live(self) -> str | None:
        return self.history()[-1]["live"] if self.history() else None

    def go_live(self, name: str, day, why: str) -> None:
        if name not in self.versions():
            raise ValueError(f"{name} is not in the registry")
        with self.log.open("a", encoding="utf-8", newline="\n") as file:
            file.write(json.dumps({"day": f"{pd.Timestamp(day):%Y-%m-%d}", "live": name, "why": why}) + "\n")

    def roll_back(self, day, why: str) -> str:
        """Back to the model that was live before this one. Nothing is trained and nothing is deleted."""
        now = self.live()
        earlier = [line["live"] for line in self.history() if line["live"] < (now or "")]
        if not earlier:
            raise ValueError("there is no earlier model to go back to")
        self.go_live(earlier[-1], day, f"rollback from {now}: {why}")
        return earlier[-1]


# ---- 5. the turn ----------------------------------------------------------------------------------------------------------
def turn(hours: pd.DataFrame, registry: Registry, today, force: bool = False) -> str | None:
    """Data in, live model out; or a stop, with the reason. The old model keeps working after a stop."""
    known = before(hours, today)
    print(f"{pd.Timestamp(today):%Y-%m-%d}")
    problems = check_data(known, today)
    print("  data     ", "ok" if not problems else "; ".join(problems))
    if problems and not force:
        return print(f"  STOPPED   {registry.live()} stays live")
    score = rehearse(known, today)
    reasons = gate(score)
    print(f"  rehearsal error {score['error']:.0%}, 'same hour last week' {score['last_week_rule']:.0%}")
    if reasons and not force:
        return print(f"  STOPPED   {reasons[0]}; {registry.live()} stays live")
    name = registry.add(fit(known), write_card(known, today, score))
    registry.go_live(name, today, "forced" if force and (problems or reasons) else "passed the gate")
    print(f"  live      {name}")
    return name


# ---- 6. watch it ----------------------------------------------------------------------------------------------------------
def watch(hours: pd.DataFrame, registry: Registry, monday, promise: float) -> bool:
    """The week after `monday`: was the live model as good as we promised? True means: the bell rings."""
    week = between(hours, monday, pd.Timestamp(monday) + WEEK)
    error = error_share(week["cnt"], forecast(registry.model(registry.live()), week))
    rings = error > ALARM * promise
    print(f"{pd.Timestamp(monday):%Y-%m-%d}  {registry.live()}  error {error:.0%}, promised {promise:.0%}{'   ALARM' if rings else ''}")
    return rings
