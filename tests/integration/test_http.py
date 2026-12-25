from src.api import app, store, initial, recompute
from fastapi.testclient import TestClient
import pytest
from paths33 import read
from src.decision import decide
from src.association import Event


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(store, "DB", tmp_path / "test.db")
    return TestClient(app)


def test_roundtrip(client):
    d = read("tests/golden/cases.json")[1]["input"]

    def post():
        return client.post("/api/v1/fuse", json=d)

    assert post().json()["fusion_result"]["manual_review"]
    assert post().status_code == 200
    d["measurement"]["measured_mm"] = 21
    assert post().status_code == 409
    u = "/api/v1/events/M02"
    r = dict(
        reviewer="TEST", cause="fixture", conclusion="NG", note="TEST ONLY", revision=0
    )
    assert client.post(u + "/review", json=r).status_code == 200
    assert client.post(u + "/review", json=r).status_code == 409
    assert client.get(u).json()["history"][0]["conclusion"] == "NG"
    assert all(
        x["inspection_id"] != "M02"
        for x in client.get("/api/v1/events?pending=true").json()
    )
    assert all(
        x["conflict_detected"]
        for x in client.get("/api/v1/events?conflict=true").json()
    )


def test_reject(client):
    d = read("tests/golden/cases.json")[7]["input"]
    assert client.post("/api/v1/fuse", json=d).status_code == 409
    assert client.get("/api/v1/events/M08").status_code == 404


def test_model(client):
    client_threshold = read("experiments/report.json")["results"]["concat"]["test"][
        "threshold"
    ]
    scores = recompute()
    assert len(scores) == len(initial) == 715
    for k, x in initial.items():
        assert abs(x["feature_score"] - scores[k]) < 1e-6
        assert int(scores[k] >= client_threshold) == x["feature_prediction"]
        assert all(x[a] == v for a, v in decide(Event(**x["raw"])).items())
    assert client.get("/api/v1/infer/SIM-TEST-0001").status_code == 200


def test_trace():
    pairs = read("datasets/synthetic_pairs/manifest.json")
    assert all(r["pairing_type"] == "synthetic" for r in pairs)
    for k in [
        "inspection_id",
        "visual_result_id",
        "audio_result_id",
        "rgb_sha",
        "pcm_sha",
    ]:
        assert len({r[k] for r in pairs if r[k]}) == len(pairs)
    for r in pairs:
        if r["split"] == "test":
            x = initial[r["inspection_id"]]["raw"]
            assert (
                x["visual"]["result_id"] == r["visual_result_id"]
                and x["audio"]["result_id"] == r["audio_result_id"]
            )
