from src.decision import decide
from src.association import Event
from paths33 import read
import pytest

cases = read("tests/golden/cases.json")


@pytest.mark.parametrize("c", cases, ids=[x["id"] for x in cases])
def test_golden(c):
    e = Event(**c["input"])
    if c["id"] == "M08":
        with pytest.raises(ValueError, match=c["expected"]):
            decide(e)
        return
    reg = []
    if c["id"] == "M01":
        e.pairing_type = "real"
        e.evidence_id = "in-memory-fixture"
        reg = [e.model_dump(mode="json")]
    x = decide(e, reg)
    assert (x["quality_status"], x["manual_review"]) == (c["expected"], c["review"])
    assert x["raw"] == e.model_dump(mode="json")
    if c["id"] == "M09":
        assert x["pairing_type"] == "synthetic"
    if c["id"] == "M10":
        assert x == decide(e)
    if c["id"] in ["M02", "M03"]:
        assert x["conflict_detected"]
    if c["id"] == "M05":
        assert "双模态" in x["rule"]


@pytest.mark.parametrize(
    "field,value",
    [
        ("batch_id", "X"),
        ("inspection_id", "X"),
        ("timestamp", "2026-01-01T00:00:03Z"),
        ("result_id", "M01V"),
        ("inspection_id", "a/b"),
        ("score", 0.8),
        ("confidence", 2),
    ],
)
def test_guard(field, value):
    d = read("tests/golden/cases.json")[0]["input"]
    d["audio"][field] = value
    with pytest.raises(ValueError):
        decide(Event(**d))


def test_forged():
    e = Event(**cases[0]["input"])
    e.pairing_type = "real"
    with pytest.raises(ValueError, match="UNVERIFIED_REAL"):
        decide(e, [])
