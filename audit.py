from paths33 import *
from collections import Counter
from hashlib import sha256
from PIL import Image
from scipy.io.wavfile import read as wav
import csv
from src.api import initial, recompute
from src.association import Event
from src.decision import decide

d = [r for r in read("datasets/synthetic_pairs/manifest.json") if r["split"] == "test"]
a = {
    r["sample"]: r
    for r in csv.DictReader((sound() / "outputs/predictions.csv").open(encoding="utf8"))
    if r["scenario"] == "test"
}
s = recompute()
delta = []
ad = []
for r in d:
    k = r["inspection_id"]
    x = initial[k]
    e = Event(**x["raw"])
    assert (
        e.visual.result_id == r["visual_result_id"]
        and e.audio.result_id == r["audio_result_id"]
    )
    assert (
        e.visual.source == r["image"]
        and e.audio.source == "D04/" + r["audio_result_id"] + ".wav"
    )
    with Image.open(vision() / e.visual.source) as im:
        assert sha256(im.convert("RGB").tobytes()).hexdigest() == r["rgb_sha"]
    assert sha256(wav(data() / e.audio.source)[1].tobytes()).hexdigest() == r["pcm_sha"]
    assert not x["conflict_detected"] or x["manual_review"]
    assert all(x[key] == val for key, val in decide(e).items())
    delta.append(abs(x["feature_score"] - s[k]))
    ad.append(abs(e.audio.score - float(a[e.audio.result_id]["score"])))
    assert int(a[e.audio.result_id]["manual_review"]) == e.audio.manual_review
assert max(ad) < 1e-5 and max(delta) < 1e-6
save(
    "experiments/audit.json",
    dict(
        test=len(d),
        matched_rgb_pcm=len(d),
        max_audio_score_diff=max(ad),
        max_feature_diff=max(delta),
        status=dict(Counter(x["quality_status"] for x in initial.values())),
        conflicts_all_routed=True,
    ),
)
