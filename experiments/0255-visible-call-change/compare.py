"""Paired video times. Use independent uploader averages for uncertainty."""

import numpy as np
from sklearn.linear_model import LogisticRegression
from sounds import bootstrap, by, indices, paired_stats

# isort: split
from archive import archive

FIELDS = [
    "strong",
    "middle",
    "reviewed",
    "generic",
    "db",
    "width",
    "regular",
    "joint",
    "wobble",
    "augmented",
]


def augment(g):
    # Calibrate linear weights on the separate reviewed audio, with the
    # embedding-model input held out by contributor fold on that audio.
    train = archive()
    x = np.array([[r["reviewed"], r["strong"]] for r in train])
    w = LogisticRegression(class_weight="balanced", C=1.0, max_iter=2000).fit(
        x, [r["beg"] for r in train]
    )
    for r in g:
        r["f"]["augmented"] = w.decision_function(
            np.column_stack([r["f"]["reviewed"], r["f"]["strong"]])
        )
    return w.coef_[0]


def pairs(r, limits=None, shift=0, margin=0, thin=None, align=False):
    if limits is None:
        limits = {"db": 1.0}
    f = r["f"]
    x, y = indices(r, margin)
    if align:
        shift -= int(np.rint(np.nan_to_num(r["stream_offset"]) * 10))

    def move(v):
        u = v + shift
        mask = (u >= 0) & (u < len(r["t"]))
        if thin is not None:
            mask &= u % 5 == thin
        return u[mask]

    x, y = move(x), move(y)
    if min(len(x), len(y)) < 4:
        return
    ok = np.ones((len(x), len(y)), bool)
    for k, eps in limits.items():
        ok &= np.abs(np.subtract.outer(f[k][x], f[k][y])) <= eps + 1e-10
    i, j = np.where(ok)
    if min(len(set(i)), len(set(j))) < 4:
        return
    return x[i], y[j]


def clip_score(r, fields, **kw):
    p = pairs(r, **kw)
    if p is None:
        return
    i, j = p
    x = np.column_stack([r["f"][s] for s in fields])
    diff = x[i] - x[j]
    ranks = np.mean(0.5 + 0.5 * np.sign(diff), axis=0)
    return {
        "uploader": r["uploader"],
        "deck": r["deck"],
        "key": r["key"],
        "rank": ranks,
        "delta": np.mean(diff, axis=0),
        "count": len(i),
        "show": len(set(i)),
        "other": len(set(j)),
    }


def describe(v, fields=FIELDS, primary=False, details=True):
    if not v:
        return {"clips": 0}
    h = by(v, "uploader")
    e = {
        "clips": len(v),
        "uploaders": len(h),
        "pairs": sum(r["count"] for r in v),
        "active": sum(r["show"] for r in v),
        "inactive": sum(r["other"] for r in v),
    }
    a, d = [
        np.stack([np.mean([r[k] for r in z], axis=0) for z in h.values()])
        for k in ("rank", "delta")
    ]
    for i, k in enumerate(fields):
        e[k] = {
            "rank": np.mean(a[:, i]),
            "win": sum(a[:, i] > 0.5 + 1e-10),
            "delta": np.mean(d[:, i]),
        }
        if details:
            e[k]["ci"] = bootstrap(a[:, i])
        if primary and k == "strong":
            e[k]["stats"] = paired_stats(a[:, i] - 0.5, True)
    if details and "reviewed" in fields:
        for u, b in [
            ("strong", "db"),
            ("strong", "generic"),
            ("strong", "reviewed"),
            ("augmented", "reviewed"),
        ]:
            if u in fields and b in fields:
                z = a[:, fields.index(u)] - a[:, fields.index(b)]
                e[u + "_vs_" + b] = {"mean": z.mean(), "ci": bootstrap(z)}
    return e


def summary(g, fields=FIELDS, primary=False, details=True, **kw):
    return describe(
        [u for r in g if (u := clip_score(r, fields, **kw)) is not None],
        fields,
        primary,
        details,
    )


def timing(g):
    # Retain common support across a short lag sweep. Matching is redone
    # for each lag, so the pairs of patches can differ.
    ks = range(-15, 16, 3)
    z = {
        k: {
            r["key"]: v
            for r in g
            if (v := clip_score(r, ["strong", "reviewed"], shift=k)) is not None
        }
        for k in ks
    }
    common = set.intersection(*[set(s) for s in z.values()])
    return {
        str(k): describe(
            [v for i, v in z[k].items() if i in common],
            ["strong", "reviewed"],
            details=False,
        )
        for k in ks
    }
