from bike_model import features


def test_a_known_hour(hours):
    """Tuesday 8 May 2012, 08:00, worked out by hand."""
    row = features(hours[(hours["dteday"] == "2012-05-08") & (hours["hr"] == 8)]).iloc[0]
    assert (row["hour"], row["dow"], row["month"], row["year"], row["hour_of_week"]) == (8, 1, 5, 1, 32)


def test_every_hour_of_the_week_has_its_own_number(hours):
    week = features(hours.tail(168))["hour_of_week"]
    assert week.notna().all() and week.nunique() == 168


def test_the_answer_is_not_an_input(hours):
    """If cnt changes, the inputs must not: tomorrow we will not know it."""
    assert features(hours).equals(features(hours.assign(cnt=0)))
