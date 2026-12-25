from paths33 import *
from .association import Event


def events():
    rows = read("datasets/synthetic_pairs/manifest.json")
    v = read("local/visual.json")
    a = read("local/audio.json")
    assert len(rows) == len(v) == len(a)
    for r, x, y in zip(rows, v, a):
        ids = {
            k: r[k] for k in ["inspection_id", "product_id", "batch_id", "timestamp"]
        }

        def signal(id, src, d):
            return dict(**ids, result_id=id, source=src, **d)

        mm = cfg["dimension_mm"]
        tol = cfg["tolerance_mm"]
        e = Event(
            **ids,
            pairing_type="synthetic",
            pair_version=r["pair_version"],
            schema_version=cfg["schema_version"],
            visual=signal(r["visual_result_id"], r["image"], x),
            audio=signal(
                r["audio_result_id"], "D04/" + r["audio_result_id"] + ".wav", y
            ),
            measurement=signal(
                "DIM-" + ids["inspection_id"],
                "fixed nominal fixture",
                dict(
                    model_version="fixture-v1",
                    measured_mm=mm,
                    tolerance_min_mm=mm - tol,
                    tolerance_max_mm=mm + tol,
                ),
            )
        )
        yield r, e
