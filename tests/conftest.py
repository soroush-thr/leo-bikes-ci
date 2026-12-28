"""Small invented hours for the tests: nine quiet weeks with a rush at 8 and 17. No real data, so the tests need no download."""
import pandas as pd
import pytest

TODAY = pd.Timestamp("2012-05-14")


@pytest.fixture
def hours() -> pd.DataFrame:
    times = pd.date_range(TODAY - pd.Timedelta(weeks=9), TODAY, freq="h", inclusive="left")
    table = pd.DataFrame({"dteday": times.normalize(), "hr": times.hour, "holiday": 0, "workingday": (times.day_of_week < 5).astype(int),
                          "weathersit": 1, "temp": 0.5, "atemp": 0.5, "hum": 0.6, "windspeed": 0.2, "cnt": 50})
    table.loc[table["hr"].isin([8, 17]), "cnt"] = 500
    return table
