"""A shared full-sample maximum over the timing and waveform rules tried so far."""

from voices import HERE, FEATURES, w  # isort: skip

import json

import numpy as np
import recipient_model as m
from crowgpt.progress import Run


def subtract_cues(x, z, parts, n_days=None):
    """Recompute train-only nuisance coefficients in each fold."""
    if n_days is not None:
        day, n = n_days
        A = np.zeros((x.shape[-2], n))
    else:
        out = np.full(x.shape[:-1], np.nan)
    for f in parts:
        cues = z[..., f.tr, :]
        weights = np.ones(cues.shape[:-1])
        train, test = x[..., f.tr, :], x[..., f.te, :]
        nuisance = np.linalg.solve(m.matrix(cues, weights, 0.01), cues.swapaxes(-2, -1) @ train)
        y = train - cues @ nuisance
        q = test - z[..., f.te, :] @ nuisance
        if n_days is not None:
            model = np.linalg.solve(m.matrix(y, weights), y.T @ np.eye(n)[day[f.tr]])
            A[f.te] = q @ model
        else:
            beta = m.fit(y, weights)
            out[..., f.te] = 0.5 + 0.5 * w.sign((q @ beta[..., None])[..., 0])
    return A if n_days is not None else out


def inputs(t, a):
    x = {k: a[k] for k in ("primary", "early40", "early100", "level", "timing")}
    x["timing_level"] = np.column_stack([a["timing"], a["level"]])
    for k in ("duration", "first", "clock"):
        x[k] = w.measurements(t, k)
    return x


def all_contrasts(t, parts, X, prior):
    n = len(t["days"])
    D = {k: w.difference(t, x) for k, x in X.items()}
    matrices = {k: m.reversal(t, parts, d) for k, d in D.items() if d.ndim == 2}
    matrices["residual"] = subtract_cues(D["primary"], D["timing_level"], parts, (t["day"], n))
    for k in ("first", "duration", "clock"):
        d = D[k]
        A = np.zeros((len(d), n))
        for f in parts:
            A[f.te] = d[f.te, None] * np.bincount(t["day"][f.tr], d[f.tr], minlength=n)
        matrices[k] = A
    b = np.zeros((len(t["day"]), n))
    b[:, 0] = np.nan_to_num(prior) * D["duration"]
    matrices["prevalence"] = b
    return matrices


def reverse(t, M, W, s):
    test = s[:, t["day"]]
    norm = W / W.sum(0)
    scores = {}
    for k, v in M.items():
        pred = v[:, 0][None, :] if k == "prevalence" else s @ v.T
        scores[k] = ((0.5 + 0.5 * w.sign(test * pred)) @ norm).mean(1)
    return scores


def shuffled(t, parts, X, prior, W, perm):
    D = {k: x[perm[:, t["x"]]] - x[perm[:, t["y"]]] for k, x in X.items()}

    def score(y):
        return (np.nan_to_num(y) @ (W / W.sum(0))).mean(1)

    result = {
        k: score(m.decisions(t, parts, d) if d.ndim == 3 else w.duration(t, parts, d))
        for k, d in D.items()
    }
    result["residual"] = score(subtract_cues(D["primary"], D["timing_level"], parts))
    result["prevalence"] = score(0.5 + 0.5 * w.sign(D["duration"]) * prior)
    return result


def family(scores, observed):
    assert set(scores) == set(observed)
    peak = np.maximum.reduce(list(scores.values()))

    def p(v, a):
        return float((1 + (v >= a - 1e-12).sum()) / (len(v) + 1))

    return {
        "n": len(peak),
        "peak_95": float(np.quantile(peak, 0.95)),
        "tests": {
            k: {"raw": p(v, observed[k]), "maximum": p(peak, observed[k])} for k, v in scores.items()
        },
    }


def main():
    run = Run("0381 Check eleven rules", ["prepare", "reverse", "shuffle", "timing"])
    rng = np.random.default_rng(3811)
    with run.stage("prepare") as progress:
        data = w.eligible()
        t = w.setup(w.select(data, 17))
        fs = w.folds(t)
        with np.load(FEATURES, allow_pickle=False) as z:
            np.testing.assert_array_equal(z["number"], [r.number for r in t["files"]])
            X = inputs(t, z)
        prior = w.prevalence(t, fs, data, 17)
        M = all_contrasts(t, fs, X, prior)
        W = w.weight_matrix(t, fs)
        observed = {k: float(a[0]) for k, a in reverse(t, M, W, np.ones((1, len(t["days"])))).items()}
        audit = shuffled(t, fs, X, prior, W, np.arange(len(t["files"]))[None, :])
        reference = json.loads((HERE / "results.json").read_text())
        ref2 = json.loads((w.HERE / "results.json").read_text())["17"]
        for k, value in observed.items():
            np.testing.assert_allclose(audit[k], value)
            np.testing.assert_allclose((reference | ref2)[k]["mean"], value)
        print(observed, flush=True)
        out = {"observed": observed}
        progress.update(1, 1)
    with run.stage("reverse") as progress:
        s = rng.choice([-1, 1], (9999, len(t["days"])))
        out["reverse"] = family(reverse(t, M, W, s), observed)
        print(out["reverse"]["tests"]["timing"], flush=True)
        progress.update(1, 1)
    with run.stage("shuffle") as progress:
        arrays = {k: [] for k in observed}
        for start in range(0, 1999, 24):
            n = min(24, 1999 - start)
            batch = shuffled(t, fs, X, prior, W, w.reassigned(t, rng, n))
            for k, a in batch.items():
                arrays[k].extend(a)
            progress.update(start + n, 1999)
        out["shuffle"] = family({k: np.array(v) for k, v in arrays.items()}, observed)
        print(out["shuffle"]["tests"]["timing"], flush=True)
    with run.stage("timing") as progress:
        x = X["timing"]
        v = m.decisions(t, fs, w.difference(t, x))[0]
        result = w.scores(t, v)
        out["timing"] = result
        out["week"] = m.draws(t, fs, x, v, result["mean"], "week", rng, 10000, progress.update)
        for name, y in [
            ("earlier", w.folds(t, earlier=True)),
            ("gap5", w.folds(t, t["gap"] >= 5)),
            ("max300", w.folds(t, t["gap"] <= 300)),
        ]:
            r = m.summarize(t, x, y)
            out[name] = {k: r[k] for k in ("n", "mean", "pooled", "equal")}
    out["passes"] = (
        max(out[key]["tests"]["timing"]["maximum"] for key in ("reverse", "shuffle")) <= 0.05
        and min(out["week"]["ci"][0], min(result["omit"].values())) > 0.5
    )
    (HERE / "checks.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    print(out["week"], out["passes"])


if __name__ == "__main__":
    main()
