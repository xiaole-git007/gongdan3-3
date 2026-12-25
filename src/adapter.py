"""Map independent 03-1/03-2 snapshots. No implicit join or inferred product identity."""

from .association import Visual, Audio, Measure


def convert(record, identity, source):
    d = record["dataset_id"]
    fields = dict(
        **identity,
        result_id=record["sample_id"],
        source=source,
        model_version=record["model_version"]
    )
    if d == "D04":
        p = record["prediction"]
        return Audio(
            **fields,
            status=p["raw_status"].upper(),
            confidence=p["confidence"],
            score=p["anomaly_score"],
            threshold=p["threshold"],
            manual_review=p["manual_review"] or p["low_confidence"],
            reasons=p["review_reasons"]
        )
    r = record["inspection_result"]
    if d == "D03":
        q = r["anomaly_score"]
        if q is None:
            if record["model_version"] != "vision_v0.5" or r["confidence"] is None:
                raise ValueError("MISSING_SCORE")
            q = r["confidence"] if r["status"] == "NG" else 1 - r["confidence"]
        return Visual(
            **fields,
            status=r["status"],
            confidence=r["confidence"],
            score=q,
            threshold=r["threshold"]
        )
    if d == "MEASURE":
        if len(r["measurements"]) != 1:
            raise ValueError("EXPECTED_ONE_CRITICAL_SIZE")
        m = r["measurements"][0]
        size = Measure(
            **fields,
            **{k: m[k] for k in ("measured_mm", "tolerance_min_mm", "tolerance_max_mm")}
        )
        expected = (
            "OK"
            if size.tolerance_min_mm <= size.measured_mm <= size.tolerance_max_mm
            else "NG"
        )
        if expected != r["status"] or expected != m["status"]:
            raise ValueError("INCONSISTENT_MEASUREMENT")
        return size
    raise ValueError("UNSUPPORTED_DATASET")
