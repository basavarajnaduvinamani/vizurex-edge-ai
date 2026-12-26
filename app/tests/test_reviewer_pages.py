from fastapi.testclient import TestClient
from app.main import app


def test_results_claims_and_order():
    text=TestClient(app).get("/results").text
    for value in ("0.956","0.83","0.63","bf4c170","We do not claim"):
        assert value in text
    assert text.index(">0.83<")<text.index(">0.956<")
    assert "Miss" in text


def test_landing_is_light():
    text=TestClient(app).get("/").text
    assert "not built" in text
    assert ".onnx" not in text
    assert "ort.min" not in text
    assert '<script' not in text
    assert 'loading="lazy"' in text
