"""Use unit embeddings to keep low-variance features from dominating transfer."""

import sys

import numpy as np
from reviewed import HERE, data
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import Normalizer, normalize

sys.path.insert(0, str(HERE.parent / "0239-voice-and-gesture"))
sys.path.insert(0, str(HERE.parent / "0240-before-contact"))

# isort: split
from marked import by
from paired import contrasts, select
from scores import all_models, base
from windows import OUT as DEV
from windows import records


class Ablation:
    def __init__(self, model):
        self.model = model

    def contribution(self, x):
        z = self.model[0].transform(x)[:, 437]
        return z * self.model[1].coef_[0, 437]

    def decision_function(self, x):
        return self.model.decision_function(x) - self.contribution(x)


def unit(g, field="loud", label="beg"):
    m = make_pipeline(
        Normalizer(), LogisticRegression(class_weight="balanced", C=2.0, max_iter=3000)
    )
    return m.fit(np.stack([r[field] for r in g]), [r[label] for r in g])


def source_models():
    archive, new, quiet = all_models()
    g = base()
    return {
        "archive": archive,
        "new": new,
        "ablated": Ablation(new),
        "quiet": quiet,
        "young": unit([r for r in g if r["age"] == "juvenile"]),
        "all": unit(g),
    }


def hand_models():
    g, _ = data()
    return {
        "reviewed": unit(g, "x"),
        "reviewed_calls": unit([r for r in g if r["crow"]], "x"),
        "any_crow": unit(g, "x", "crow"),
    }


def video_rows(g=None, path=DEV):
    return [
        r | {"x": np.load(path / f"{r['key']}.npz")["feat"]}
        for r in (records() if g is None else g)
        if not r["missing"]
    ]


class Linear:
    def __init__(self, w):
        self.w = w

    def decision_function(self, x):
        return normalize(x) @ self.w


def display_model(train, matched=False):
    """Mean of within-clip differences, with each uploader equally weighted."""
    pairs = []
    for r in contrasts(train, matched=matched):
        if r["kind"] != "D":
            continue
        x = normalize(r["x"])
        i, j = r["i"], r["j"]
        if matched:
            db = r["s"][:, -1]
            m, k = np.where(abs(db[i, None] - db[j][None, :]) <= 1.0)
            i, j = i[m], j[k]
        pairs.append({"uploader": r["uploader"], "w": x[i].mean(0) - x[j].mean(0)})
    vec = np.mean(
        [np.mean([p["w"] for p in v], 0) for v in by(pairs, "uploader").values()], 0
    )
    return Linear(vec / np.linalg.norm(vec))


def with_scores(r, models):
    pred = {k: m.decision_function(r["x"]) for k, m in models.items()}
    return r | {"pred": pred}


def predict(g, models, loo=True):
    out = []
    for u, h in by(g, "uploader").items():
        add = {}
        if loo:
            train = [r for r in g if r["uploader"] != u]
            add = {
                "display": display_model(train),
                "equal_display": display_model(train, True),
            }
        for v in h:
            out.append(with_scores(v, models | add))
    return out


def primary_input(g, name):
    result = []
    for r in g:
        s = r["s"].copy()
        # Replace the new-model column to reuse the entire 0239/0240 code path.
        s[:, 1] = r["pred"][name]
        result.append(r | {"s": s})
    return result


def feature_check(z, model):
    ab = Ablation(model)
    out = {
        "train_mean": model[0].mean_[437],
        "sd": model[0].scale_[437],
        "coefficient": model[1].coef_[0, 437],
    }
    for kind, cond in [("D", "active"), ("D", "inactive"), ("C", "inactive")]:
        x = np.vstack(
            [
                r["x"][keep]
                for r in z
                if r["kind"] == kind and (keep := select(r, cond)).any()
            ]
        )
        val = ab.contribution(x)
        total = model.decision_function(x)
        out[kind + "_" + cond] = {
            "n": len(x),
            "sd_max": np.abs(model[0].transform(x)[:, 437]).max(),
            "mean_contribution": val.mean(),
            "mean_prediction": total.mean(),
            "median_prediction": np.median(total),
            "larger_than_rest": np.mean(abs(val) > abs(total - val)),
        }
    return out
