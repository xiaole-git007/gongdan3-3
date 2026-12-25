import joblib, numpy as np
from pathlib import Path
from paths33 import ROOT


def infer(model, visual, audio, v, a):
    pieces = [
        np.column_stack([model["encoders"][k].transform(x.astype(np.float64)), s])
        for k, x, s in [("visual", visual, v), ("audio", audio, a)]
    ]
    return model["heads"]["concat"].predict_proba(np.hstack(pieces))[:, 1]


if __name__ == "__main__":
    m = joblib.load(ROOT / "models/fusion.joblib")
    d = np.load(ROOT / "models/test.npz")
    print(infer(m, d["visual"], d["audio"], d["v"], d["a"])[:10])
