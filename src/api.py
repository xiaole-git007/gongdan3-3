from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from paths33 import *
from .association import Event
from .decision import decide
from . import store
from .store import Review
from typing import Literal
from functools import lru_cache
import numpy as np, joblib
from infer import infer
from scipy.io import wavfile
from pydantic import BaseModel

app = FastAPI(title="工单 03-3 · 质量融合", version="1.0")
initial = {x["inspection_id"]: x for x in read(ROOT / "experiments/test.json")}
report = read(ROOT / "experiments/report.json")
assert report["config"] == cfg, "配置变化，请重新生成实验"


def item(uid):
    x = initial.get(uid) or store.extra().get(uid)
    if not x:
        raise HTTPException(404, "UNKNOWN_EVENT")
    return x


@app.post("/api/v1/fuse")
def fuse(e: Event):
    try:
        row = decide(e)
        store.register(row, initial)
        return dict(inspection_id=e.inspection_id, fusion_result=row)
    except ValueError as exc:
        raise HTTPException(409, str(exc))


@app.get("/api/v1/events")
def events(conflict: bool = False, pending: bool = False):
    latest = {r["uid"]: r for r in store.history()}
    result = []
    for x in list(store.extra().values()) + list(initial.values()):
        uid = x["inspection_id"]
        reviewed = latest.get(uid, {}).get("conclusion")
        todo = (
            x["manual_review"] or bool(x.get("error")) or reviewed == "REVIEW"
        ) and reviewed not in ["OK", "NG"]
        if conflict and not x["conflict_detected"] or pending and not todo:
            continue
        result.append(
            dict(
                **{
                    k: x.get(k)
                    for k in [
                        "inspection_id",
                        "conflict_detected",
                        "manual_review",
                        "pairing_type",
                        "quality_status",
                        "error",
                        "visual_status",
                        "audio_status",
                    ]
                },
                reviewed=reviewed,
                pending=todo,
                product_id=x["raw"]["product_id"]
            )
        )
    return result


@app.get("/api/v1/events/{uid}")
def details(uid: str):
    return dict(**item(uid), history=store.history(uid), has_media=uid in initial)


@app.post("/api/v1/events/{uid}/review")
def review(uid: str, r: Review):
    item(uid)
    try:
        return store.append(uid, r)
    except ValueError as exc:
        raise HTTPException(409, str(exc))


@app.get("/api/v1/report")
def results():
    return report


@app.get("/api/v1/export/{kind}")
def export(
    kind: Literal["scores", "reviews", "errors", "tests", "pairs", "real", "golden"]
):
    if kind == "reviews":
        return store.history()
    if kind == "errors":
        return [x for x in initial.values() if x["error"]]
    files = dict(
        scores="experiments/scores.csv",
        tests="experiments/pytest.txt",
        pairs="datasets/synthetic_pairs/manifest.json",
        real="datasets/real_pairs/manifest.json",
        golden="tests/golden/cases.json",
    )
    return FileResponse(ROOT / files[kind], filename=kind + Path(files[kind]).suffix)


def media_path(uid, kind):
    if uid not in initial:
        raise HTTPException(404, "NO_LOCAL_SOURCE")
    raw = initial[uid]["raw"]
    try:
        path = (vision() if kind == "visual" else data()) / raw[kind]["source"]
        if path.is_file():
            return path
    except StopIteration:
        pass
    raise HTTPException(404, "SOURCE_OFFLINE")


@app.get("/api/v1/media/{uid}/{kind}")
def media(uid: str, kind: Literal["visual", "audio"]):
    return FileResponse(media_path(uid, kind))


@app.get("/api/v1/wave/{uid}")
def wave(uid: str):
    rate, x = wavfile.read(media_path(uid, "audio"))
    peaks = np.abs(x.astype(float)).reshape(100, -1).max(axis=1)
    return dict(seconds=len(x) / rate, peaks=(peaks / max(1, peaks.max())).tolist())


@lru_cache
def recompute():
    model = joblib.load(ROOT / "models/fusion.joblib")
    with np.load(ROOT / "models/test.npz") as d:
        s = infer(model, d["visual"], d["audio"], d["v"], d["a"])
        return dict(zip(d["ids"], s.tolist()))


@app.get("/api/v1/infer/{uid}")
def predict(uid: str):
    if uid not in initial:
        raise HTTPException(404, "FEATURES_UNAVAILABLE")
    s = recompute()[uid]
    return dict(
        inspection_id=uid,
        pairing_type="synthetic",
        model_version=cfg["model_version"],
        score=s,
        threshold=report["results"]["concat"]["test"]["threshold"],
    )


app.mount("/", StaticFiles(directory=ROOT / "web", html=True))
