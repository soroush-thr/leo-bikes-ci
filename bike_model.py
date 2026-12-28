"""Leo's model from course 1-1 (chapters 6 and 8): the hour, the calendar and the weather in, rentals out.

Nothing about the model is new in this chapter. New is everything around it: see loop_kit.py.
"""
from pathlib import Path

import lightgbm as lgb
import pandas as pd

HERE = Path(__file__).resolve().parent
WEEK = pd.Timedelta(days=7)
SETTINGS = dict(n_estimators=500, learning_rate=0.03, num_leaves=35, min_child_samples=35, subsample=0.57, subsample_freq=1,
                colsample_bytree=0.97, random_state=0)


def load_hours() -> pd.DataFrame:
    """Every hour from January 2011 to August 2012, in time order. Later hours are not in the file: they are the locked test period."""
    return pd.read_csv(HERE / "data" / "bike_hour.csv", parse_dates=["dteday"]).sort_values(["dteday", "hr"], ignore_index=True)


def before(hours: pd.DataFrame, day) -> pd.DataFrame:
    """What we knew on the morning of `day`."""
    return hours[hours["dteday"] < pd.Timestamp(day)]


def between(hours: pd.DataFrame, start, end) -> pd.DataFrame:
    """From `start` (included) to `end` (not included)."""
    return hours[(hours["dteday"] >= pd.Timestamp(start)) & (hours["dteday"] < pd.Timestamp(end))]


def features(hours: pd.DataFrame) -> pd.DataFrame:
    day = hours["dteday"].dt
    out = pd.DataFrame({"hour": hours["hr"], "dow": day.day_of_week, "workingday": hours["workingday"], "holiday": hours["holiday"],
                        "month": day.month, "year": day.year - 2011, "weather": hours["weathersit"], "temp": hours["temp"],
                        "atemp": hours["atemp"], "hum": hours["hum"], "windspeed": hours["windspeed"]})
    out["hour_of_week"] = pd.Categorical(out["dow"] + out["hour"] * 24, categories=range(168))
    return out


def fit(hours: pd.DataFrame) -> lgb.Booster:
    return lgb.LGBMRegressor(**SETTINGS, n_jobs=4, verbose=-1).fit(features(hours), hours["cnt"]).booster_


def forecast(model: lgb.Booster, hours: pd.DataFrame) -> pd.Series:
    return pd.Series(model.predict(features(hours)).clip(0), index=hours.index)


def error_share(real: pd.Series, guess: pd.Series) -> float:
    """Wrong bikes for every rented bike: 0.20 means 20 wrong for every 100 rented. Fair in quiet and busy months alike."""
    return float((real - guess).abs().sum() / real.sum())


def same_hour_last_week(hours: pd.DataFrame, target: pd.DataFrame) -> pd.Series:
    """The forecast that needs no model. A missing hour takes the average of that week."""
    known = hours.set_index(["dteday", "hr"])["cnt"]
    guess = pd.Series([known.get((d - WEEK, h)) for d, h in zip(target["dteday"], target["hr"])], index=target.index, dtype=float)
    return guess.fillna(guess.mean())
