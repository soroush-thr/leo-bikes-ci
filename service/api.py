"""The forecast service. The model is inside the image, next to this code: one version number for both."""
import json
import os
from pathlib import Path

import lightgbm as lgb
import pandas as pd
from fastapi import FastAPI

from bike_model import forecast

HERE = Path(__file__).resolve().parent
MODEL = Path(os.environ.get("MODEL_DIR", HERE.parent / "model"))
COMMIT = os.environ.get("COMMIT", "unknown")

model = lgb.Booster(model_str=(MODEL / "model.txt").read_text(encoding="utf-8"))
card = json.loads((MODEL / "card.json").read_text(encoding="utf-8"))
weather = pd.read_csv(HERE / "weather.csv", parse_dates=["dteday"])        # the weather of one day; in chapter 2 it came from the database
app = FastAPI(title="Leo's bike forecast")


@app.get("/forecast")
def day_forecast():
    bikes = [round(b) for b in forecast(model, weather)]
    return {"day": f"{weather['dteday'][0]:%Y-%m-%d}", "commit": COMMIT, "knows_until": card["knows_until"],
            "hours": [{"hour": int(h), "bikes": b} for h, b in zip(weather["hr"], bikes)]}

# One day of forecasts; the weather of the day is in weather.csv
