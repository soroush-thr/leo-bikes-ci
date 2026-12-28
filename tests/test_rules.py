import pandas as pd
import pytest

from bike_model import error_share
from loop_kit import check_data, gate

TODAY = "2012-05-14"


def test_good_data_passes(hours):
    assert check_data(hours, TODAY) == []


def test_celsius_is_stopped(hours):
    last_week = hours["dteday"] >= "2012-05-07"
    hours.loc[last_week, "temp"] = 20.5                 # degrees instead of 0 to 1
    assert "temp" in check_data(hours, TODAY)[0]


def test_missing_days_are_stopped(hours):
    assert "2012-05-10" in check_data(hours[hours["dteday"] != "2012-05-10"], TODAY)[0]


@pytest.mark.parametrize("error, says_no", [(0.12, False), (0.29, True), (0.30, True)])
def test_gate(error, says_no):
    assert bool(gate({"error": error, "last_week_rule": 0.29})) == says_no


def test_error_share():
    assert error_share(pd.Series([100, 100]), pd.Series([90, 130])) == pytest.approx(0.20)      # 40 wrong for 200 rented
