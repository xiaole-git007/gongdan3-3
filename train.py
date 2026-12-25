from paths33 import *
from src.fusion import *
from src.events import events
from src.decision import decide
import joblib, csv, hashlib
from collections import Counter

pairs = list(events())
r, e = zip(*pairs)
ids = [a.inspection_id for a in e]
for k in ("inspection_id", "visual_result_id", "audio_result_id", "rgb_sha", "pcm_sha"):
    assert len({x[k] for x in r if x[k]}) == len(r)
split = np.array([a["split"] for a in r])
tr, va, te = [split == k for k in ["train", "valid", "test"]]
y = np.array([a["target"] for a in r])
ev = [decide(a) for a in e]
model = {"config": cfg, "encoders": {}, "heads": {}, "thresholds": {}}
scores = {}
report = {}
z = []
for k in ["visual", "audio"]:
    enc, x = encode(np.load("local/" + k + ".npy"), tr)
    model["encoders"][k] = enc
    s = np.array([getattr(a, k).score for a in e])
    scores[k] = s
    z.append(np.column_stack([x, s]))
for k, h in zip(["image_head", "sound_head", "concat"], [z[0], z[1], np.hstack(z)]):
    model["heads"][k], scores[k] = fit(h, y, tr)
scores["weighted"] = np.array(
    [a["weighted"]["score"] if a["weighted"] else np.nan for a in ev]
)
scores["rule"] = np.array(
    [np.nan if a["manual_review"] else float(a["quality_status"] == "NG") for a in ev]
)
for k, s in scores.items():
    v = va & np.isfinite(s)
    t = 0.5 if k == "rule" else choose(y[v], s[v])
    model["thresholds"][k] = t
    report[k] = {
        name: metrics(y[m], s[m], t) for m, name in [(va, "valid"), (te, "test")]
    }
    if k == "rule":
        for item in report[k].values():
            item["auroc"] = None
    print(k, report[k]["test"])
joblib.dump(model, "models/fusion.joblib", compress=3)
ix = np.flatnonzero(te)
np.savez_compressed(
    "models/test.npz",
    ids=np.array(ids)[te],
    visual=np.load("local/visual.npy")[te],
    audio=np.load("local/audio.npy")[te],
    v=scores["visual"][te],
    a=scores["audio"][te],
)
items = []
with open("experiments/scores.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["inspection_id", "split", "target", *scores])
    for i in range(len(y)):
        w.writerow(
            [
                ids[i],
                split[i],
                y[i],
                *[s[i] if np.isfinite(s[i]) else "" for s in scores.values()],
            ]
        )
for i in ix:
    prediction = int(scores["concat"][i] >= model["thresholds"]["concat"])
    err = "" if prediction == y[i] else "FP" if prediction else "FN"
    attribution = (
        ""
        if not err
        else (
            "双正常误报"
            if err == "FP"
            else (
                "双异常漏检"
                if r[i]["audio_label"] and r[i]["visual_label"]
                else "仅音频异常漏检" if r[i]["audio_label"] else "仅视觉异常漏检"
            )
        )
    )
    items.append(
        dict(
            **ev[i],
            feature_score=float(scores["concat"][i]),
            model_version=cfg["model_version"],
            feature_prediction=prediction,
            target=int(y[i]),
            error=err,
            attribution=attribution,
            visual_label=r[i]["visual_label"],
            audio_label=r[i]["audio_label"]
        )
    )
save("experiments/test.json", items)
save(
    "experiments/report.json",
    dict(
        config=cfg,
        pairing_type="synthetic",
        manifest_sha=hashlib.sha256(
            Path("datasets/synthetic_pairs/manifest.json").read_bytes()
        ).hexdigest(),
        sizes=dict(Counter(split.tolist())),
        real=0,
        results=report,
        errors=dict(Counter(a["attribution"] for a in items if a["error"])),
        conflicts=sum(a["conflict_detected"] for a in items),
        review=sum(a["manual_review"] for a in items),
    ),
)
save("schemas/example.json", items[0]["raw"])
