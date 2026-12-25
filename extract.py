from paths33 import *
import sys, subprocess, hashlib
import numpy as np

rows = read(ROOT / "datasets/synthetic_pairs/manifest.json")
if len(sys.argv) == 1:
    for mode in ["visual", "audio"]:
        subprocess.run([sys.executable, __file__, mode], check=True)
    sys.exit()
mode = sys.argv[1]
isv = mode == "visual"
base = vision() if isv else sound()
os.chdir(base)
sys.path.insert(0, str(base))
import torch

torch.manual_seed(cfg["seed"])
if isv:
    from src.classification.model import features, threshold, cv2, expit

    head = np.load("models/cast.npz")
    names = [
        "models/resnet50-11ad3fa6.pth",
        "models/cast.npz",
        "configs/casting/threshold.json",
    ]
    t = threshold(True)
else:
    from src.policy import Fusion, specs, floor_ratio, tensor, transform, wavfile

    m = Fusion()
    t = m.t
    names = ["models/plain.pt", "models/standard.pt", "models/fusion.json"]
vectors = []
raw = []
with torch.inference_mode():
    for start in range(0, len(rows), 32):
        batch = rows[start : start + 32]
        if isv:
            z = (
                features([cv2.imread(r["image"]) for r in batch], True)
                .mean((2, 3))
                .cpu()
                .numpy()
            )
            p = expit(z @ head["w"] + head["bias"])
            raw.extend(
                [
                    dict(
                        status="NG" if q >= t else "OK",
                        confidence=float(q if q >= t else 1 - q),
                        score=float(q),
                        threshold=t,
                        model_version=cfg["vision"],
                    )
                    for q in p
                ]
            )
        else:
            u = (
                np.stack(
                    [
                        wavfile.read(data() / "D04" / (r["audio_result_id"] + ".wav"))[
                            1
                        ]
                        for r in batch
                    ]
                ).astype("f")
                / 32768
            )
            x = specs(u).cpu().numpy()
            z = (
                torch.cat(
                    [
                        d.net[:-1](transform(tensor(x), d.name)[:, None])
                        for d in [m.a, m.b]
                    ],
                    1,
                )
                .cpu()
                .numpy()
            )
            for s, f, b, w in zip(m(x), floor_ratio(x), m.b(x), u):
                d = m.decision(
                    s,
                    f,
                    rms=np.sqrt(np.mean(w * w)),
                    clipped=np.mean(abs(w) >= 0.999),
                    secondary=b,
                )
                raw.append(
                    dict(
                        status=d["raw_status"].upper(),
                        confidence=d["confidence"],
                        score=float(s),
                        threshold=t,
                        model_version=m.meta["version"],
                        reasons=d["review_reasons"],
                        manual_review=d["manual_review"],
                    )
                )
        vectors.append(z)
        if start % 640 == 0:
            print(mode, start, z.shape, flush=True)
np.save(ROOT / "local" / mode, np.vstack(vectors))
save(ROOT / "local" / (mode + ".json"), raw)
save(
    ROOT / "experiments" / (mode + "-sources.json"),
    dict(
        commit=subprocess.check_output(["git", "rev-parse", "HEAD"]).decode().strip(),
        weights={n: hashlib.sha256(Path(n).read_bytes()).hexdigest() for n in names},
    ),
)
