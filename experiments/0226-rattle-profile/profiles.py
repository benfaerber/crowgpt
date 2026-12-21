"""Compare temporal profiles of two groups of recording descriptions."""

import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0224-fast-and-slow"))
from trains import F, hooded, sound

# isort: split
from paired import save, stats, tone
from pulse import pulse_envelope
from transfer import click

KEYS = ["interior", "early", "late", "terminal", "count"]


__all__ = [
    "avg",
    "contrast",
    "features",
    "fit",
    "identity",
    "records",
    "save",
    "strata",
    "summarize",
]


def identity(text, name):
    # Conservative text rule. Even an unqualified name is not proof of the source.
    if "?" in text or re.search(
        r"likely|typical for|probably|presum", text, re.IGNORECASE
    ):
        return False
    term = "L.C." if name == "lc" else "Mave"
    return any(
        abs(i.start() - j.start()) <= 65
        for i in re.finditer(re.escape(term), text)
        for j in re.finditer("rattl", text, re.IGNORECASE)
    )


def features(r, src):
    t = r["train"]
    gaps = np.diff(t["pulses"]) * 2.0
    mid = gaps[1:-1]
    name = "lc" if r["lc"] else "mave" if r["mave"] else "other"
    env = pulse_envelope(sound(r))
    valid = t["first"] >= 175 and len(env) - t["last"] >= 175
    return {
        "who": name,
        "day": r["group"],
        "year": r["group"][:4],
        "half": r["half"],
        "device": src["device"],
        "site": src["site"],
        "certain": identity(src["text"], name) if name != "other" else False,
        "unmarked": not (r["coo"] or r["click"]),
        "annotated": r["coo"],
        "verified": src["verified"],
        "interior": mid.mean(),
        "early": mid[:3].mean(),
        "late": mid[-3:].mean(),
        "terminal": gaps[-1] - gaps[-4:-1].mean(),
        "count": t["n"],
        "level": t["level"],
        "valid": valid,
        "tone": tone(t["after"]),
        "before": tone(t["before"]),
        "contrast": t["after"]["fall"] if t["after"] else None,
        "click": bool(click.clicks(env, t, 1)),
        "precursor": bool(click.clicks(env, t, -1)),
    }


def records():
    src = {r["id"]: r for r in F.corpus()}
    return [features(r, src[r["id"]]) for r in hooded(0, 8) + hooded(1, 8)]


def avg(g, keys):
    by = defaultdict(list)
    for r in g:
        by[r["day"]].append([float(r[k]) for k in keys])
    return np.array([np.mean(x, axis=0) for x in by.values()])


def strata(g, keys):
    return [avg([r for r in g if r["who"] == w], keys) for w in ("lc", "mave")]


def fit(g):
    a, b = strata(g, KEYS)
    model = make_pipeline(
        StandardScaler(),
        LogisticRegression(C=0.5, class_weight="balanced", max_iter=2000),
    )
    return model.fit(np.r_[a, b], np.r_[np.zeros(len(a)), np.ones(len(b))])


def summarize(g):
    q = [r for r in g if r["valid"]]
    v = KEYS + ["level"]
    checks = {}
    if q:
        for x, y in [("click", "precursor"), ("tone", "before")]:
            checks[x] = {
                "after": sum(r[x] for r in q),
                "before": sum(r[y] for r in q),
                "test": stats([(r["day"], r[x], r[y]) for r in q]),
            }
    d = defaultdict(lambda: defaultdict(list))
    for r in q:
        d[r["day"]][r["tone"]].append(r["terminal"])
    checks["same_day"] = stats(
        [
            (key, np.mean(s[False]), np.mean(s[True]))
            for key, s in d.items()
            if len(s) == 2
        ]
    )
    return dict(
        n=len(g),
        days=len({r["day"] for r in g}),
        devices=len({r["device"] for r in g}),
        sites=len({r["site"] for r in g}),
        certain=sum(r["certain"] for r in g),
        marked=sum(r["annotated"] for r in g),
        usable=len(q),
        values=dict(zip(v, avg(g, v).mean(0).tolist(), strict=True)) if g else {},
        **checks,
    )


def contrast(g):
    v = KEYS + ["pred"]
    a, b = strata(g, v)
    out = {"lc": len(a), "mave": len(b), "n": len(g)}
    if not len(a) or not len(b):
        return out
    rng = np.random.default_rng(226)
    u = rng.dirichlet(np.ones(len(a)), size=10000)
    w = rng.dirichlet(np.ones(len(b)), size=10000)
    for i, key in enumerate(v):
        delta = b[None, :, i] - a[:, None, i]
        perf = (delta > 1e-7) + 0.5 * (abs(delta) <= 1e-7)

        def effect(m):
            low, high = np.quantile(np.sum((u @ m) * w, axis=1), [0.025, 0.975])
            return [m.mean(), low, high]

        out[key] = {
            "means": [a[:, i].mean(), b[:, i].mean()],
            "delta": effect(delta),
            "auc": effect(perf),
        }
    return out
