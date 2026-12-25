import numpy as np
from paths33 import cfg
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    precision_recall_curve,
    roc_auc_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)


def encode(z, mask):
    z = z.astype(np.float64)
    enc = make_pipeline(
        StandardScaler(),
        PCA(
            n_components=64,
            whiten=True,
            random_state=cfg["seed"],
            svd_solver="randomized",
        ),
    )
    enc.fit(z[mask])
    return enc, enc.transform(z)


def fit(z, y, mask):
    head = LogisticRegression(
        C=cfg["C"], class_weight="balanced", max_iter=1500, random_state=cfg["seed"]
    )
    head.fit(z[mask], y[mask])
    return head, head.predict_proba(z)[:, 1]


def choose(y, s):
    p, r, t = precision_recall_curve(y, s)
    return float(t[np.argmax((2 * p * r / (p + r + 1e-12))[:-1])])


def metrics(y, s, t):
    keep = np.isfinite(s)
    yt = y[keep]
    p = s[keep] >= t
    tn, fp, fn, tp = confusion_matrix(yt, p, labels=[0, 1]).ravel().tolist()
    return dict(
        threshold=t,
        n=len(y),
        covered=len(yt),
        coverage=float(keep.mean()),
        tn=tn,
        fp=fp,
        fn=fn,
        tp=tp,
        f1=float(f1_score(yt, p, zero_division=0)),
        precision=float(precision_score(yt, p, zero_division=0)),
        recall=float(recall_score(yt, p, zero_division=0)),
        auroc=float(roc_auc_score(yt, s[keep])) if len(set(yt)) == 2 else None,
    )
