import json

from fastapi.testclient import TestClient

from bike_model import fit


def test_service_answers(hours, tmp_path, monkeypatch):
    """From training to the answer over HTTP, with a tiny model."""
    (tmp_path / "model.txt").write_text(fit(hours).model_to_string(), encoding="utf-8")
    (tmp_path / "card.json").write_text(json.dumps({"knows_until": "2012-05-14"}), encoding="utf-8")
    monkeypatch.setenv("MODEL_DIR", str(tmp_path))
    monkeypatch.setenv("COMMIT", "abc1234")
    from service.api import app

    answer = TestClient(app).get("/forecast").json()
    bikes = [h["bikes"] for h in answer["hours"]]
    assert answer["commit"] == "abc1234" and len(bikes) == 24 and min(bikes) >= 0
    assert bikes[8] > 3 * bikes[3]
