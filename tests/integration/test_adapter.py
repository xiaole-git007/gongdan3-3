from paths33 import read
from src.adapter import convert
from src.association import Event
from src.decision import decide
from fastapi.testclient import TestClient
from src.api import store, app


def test_upstream_snapshots(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB", tmp_path / "example.db")
    src = read("tests/golden/upstream.json")
    base = dict(
        inspection_id="EXAMPLE",
        product_id="SIM-DEMO",
        batch_id="SIM-DEMO",
        timestamp="2026-01-01T00:00:00Z",
    )
    v, m, a = [
        convert(src[k], base, "tests/golden/upstream.json#" + k)
        for k in ["D03", "MEASURE", "D04"]
    ]
    e = Event(
        **base,
        pairing_type="synthetic",
        pair_version="contract-demo",
        schema_version="1.0",
        visual=v,
        measurement=m,
        audio=a
    )
    result = (
        TestClient(app)
        .post("/api/v1/fuse", json=e.model_dump(mode="json"))
        .json()["fusion_result"]
    )
    assert result == decide(e)
    assert result["measurement_status"] == src["MEASURE"]["inspection_result"]["status"]
    assert result["raw"]["audio"]["score"] == src["D04"]["prediction"]["anomaly_score"]
    assert (
        result["raw"]["visual"]["status"] == src["D03"]["inspection_result"]["status"]
    )
