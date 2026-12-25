from paths33 import *
from hashlib import sha256
from datetime import datetime, timedelta, timezone
import csv
from scipy.io.wavfile import read as wav
from PIL import Image
from collections import Counter


def key(id):
    return sha256((cfg["pair_version"] + id).encode()).hexdigest()


pics = read(vision() / "datasets/D03.json")
sounds = list(csv.DictReader((sound() / "outputs/split.csv").open()))
out = []
seen = set()
excluded = []
for split in ["test", "valid", "train"]:
    groups = [[], []]
    for r in pics:
        if r["split"] != ("val" if split == "valid" else split):
            continue
        with Image.open(vision() / r["input_path"]) as im:
            h = sha256(im.convert("RGB").tobytes()).hexdigest()
        if h in seen:
            continue
        seen.add(h)
        groups[r["ground_truth"]["y"]].append((key(r["case_id"]), r, h))
    for g in groups:
        g.sort()
    clips = sorted(
        [(i, r) for i, r in enumerate(x for x in sounds if x["split"] == split)],
        key=lambda z: key(z[1]["id"]),
    )
    counts = Counter()
    for ix, (i, a) in enumerate(clips):
        y = int(a["y"])
        c = counts[y] % 2
        counts[y] += 1
        if not any(groups):
            break
        _, v, h = (groups[c] or groups[1 - c]).pop()
        rate, x = wav(data() / "D04" / (a["id"] + ".wav"))
        assert (
            rate == 16000
            and sha256(x.tobytes()).hexdigest() == a["sha"]
            and a["sha"] not in seen
        )
        seen.add(a["sha"])
        uid = f"SIM-{split.upper()}-{ix+1:04d}"
        vy = v["ground_truth"]["y"]
        out.append(
            dict(
                inspection_id=uid,
                product_id="P-" + uid,
                batch_id="SIM-" + split,
                timestamp=(
                    datetime(2026, 1, 1, tzinfo=timezone.utc)
                    + timedelta(seconds=10 * len(out))
                ).isoformat(),
                pairing_type="synthetic",
                pair_version=cfg["pair_version"],
                split=split,
                visual_result_id=v["case_id"],
                audio_result_id=a["id"],
                image=v["input_path"],
                pcm_sha=a["sha"],
                rgb_sha=h,
                audio_index=i,
                visual_label=vy,
                audio_label=y,
                target=max(vy, y),
                condition=a["condition"],
            )
        )
    print(
        split,
        Counter(
            (r["visual_label"], r["audio_label"]) for r in out if r["split"] == split
        ),
        flush=True,
    )
used = {r[k] for r in out for k in ["visual_result_id", "audio_result_id"]}
for id in [v["case_id"] for v in pics] + [
    a["id"] for a in sounds if a["id"].startswith("D04")
]:
    if id not in used:
        excluded.append(id)
Path("datasets/synthetic_pairs").mkdir(exist_ok=True)
save("datasets/quarantine.json", excluded)
save("datasets/synthetic_pairs/manifest.json", out)
