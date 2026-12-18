import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0488-who-was-in-view"))
import chaffinch_audience as au  # isort: skip

import csv
from collections import Counter, defaultdict
from itertools import combinations
from math import comb

import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp, softmax

rc = au.rc


def allocations(labels, y):
    for group in np.unique(labels):
        ix = np.flatnonzero(labels == group)
        k = int(y[ix].sum())
        if k in (0, len(ix)):
            continue
        mat = np.zeros((comb(len(ix), k), len(ix)), int)
        for j, sel in enumerate(combinations(range(len(ix)), k)):
            mat[j, list(sel)] = 1
        yield ix, mat


def scenarios(group, y, control, features):
    # Enumerate possible assignments per stratum, including fixed strata implicitly.
    target = 0
    observed = np.zeros(features.shape[1])
    choices = []
    for ix, m in allocations(group, y):
        target += int(y[ix] @ control[ix])
        observed += y[ix] @ features[ix]
        choices.append((m @ control[ix], m @ features[ix]))
    return choices, target, observed


def simulate(group, y, control, z, rng, reps=99999):
    choices, target, obs = scenarios(group, y, control, z)
    known = y @ z - obs
    # ways[i][s] counts the assignments from i onward adding exactly s coincidences.
    ways = [Counter() for _ in range(len(choices) + 1)]
    ways[-1][0] = 1
    for i in range(len(choices) - 1, -1, -1):
        for k in choices[i][0]:
            for val, num in ways[i + 1].items():
                ways[i][int(k) + val] += num
    totals = np.full(reps, target)
    stats = np.zeros((reps, len(obs)))
    for i, (k, z1) in enumerate(choices):
        before = totals.copy()
        for state in np.unique(before):
            ids = np.flatnonzero(before == state)
            counts = np.array([ways[i + 1][state - v] for v in k], float)
            assert np.isclose(counts.sum(), ways[i][state])
            draw = rng.choice(len(counts), len(ids), p=counts / counts.sum())
            stats[ids] += z1[draw]
            totals[ids] -= k[draw]
    assert not np.any(totals)
    return {
        "assignments": ways[0][target],
        "variable_sessions": len(choices),
        "observed": (known + obs).tolist(),
        "expected": (known + stats.mean(0)).tolist(),
        "tail": ((1 + (stats >= obs - 1.0e-9).sum(0)) / (reps + 1)).tolist(),
    }


def predict(group, y, x, outer):
    options = list(allocations(group, y))
    rows = []
    for label in np.unique(outer):
        include = outer != label
        scales = x[include].std(0)
        mat = x / np.where(scales > 1.0e-10, scales, 1.0)
        train = []
        test = []
        for ix, m in options:
            assert len(set(outer[ix])) == 1
            # Features relative to the actual assignment within a stratum.
            candidates = (m - y[ix]) @ mat[ix]
            (train if include[ix[0]] else test).append(candidates)
        if not test:
            continue

        def fn(b, train=train):
            loss = 0.5 * (b @ b)
            grad = b.copy()
            for M in train:
                loss += logsumexp(M @ b)
                grad += softmax(M @ b) @ M
            return loss, grad

        r = minimize(
            fn,
            np.zeros(mat.shape[1]),
            jac=True,
            method="L-BFGS-B",
            options={"gtol": 1.0e-9, "ftol": 1.0e-12},
        )
        if not r.success:
            raise ValueError(str(r.message))
        prob = [float(np.exp(-logsumexp(M @ r.x))) for M in test]
        rows.append(
            {
                "groups": len(test),
                "p": prob,
                "bits": float(-np.log2(prob).sum()),
                "null": float(sum(np.log2(len(M)) for M in test)),
                "weights": r.x.tolist(),
            }
        )
    return rows


def gain(group, y, base, extra, outer):
    a = predict(group, y, base, outer)
    b = predict(group, y, np.column_stack([base, extra]), outer)
    results = []
    for x1, x2 in zip(a, b, strict=True):
        results.append(
            {
                "groups": x1["groups"],
                "bits": x1["bits"] - x2["bits"],
                "p_before": x1["p"],
                "p_after": x2["p"],
                "beta": x2["weights"][-1],
            }
        )
    return {
        "before": sum(v["bits"] for v in a),
        "after": sum(v["bits"] for v in b),
        "null": sum(v["null"] for v in a),
        "positive": sum(t["bits"] > 0 for t in results),
        "folds": results,
    }


def predator():
    d = rc.SOURCE / "PredPlayback_data.csv"
    rows = defaultdict(dict)
    with d.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            site = tuple(float(row[s]) for s in ("Lat_deg", "Long_deg"))
            assert row["Playback"] not in rows[site]
            rows[site][row["Playback"]] = row
    assert len(rows) == 20 and all(len({t["Bird_ID"] for t in v.values()}) == 1 for v in rows.values())
    tab = [v[s] for v in rows.values() for s in ("Hawk", "Crow")]

    def numeric(name):
        return np.array([float(r[name]) for r in tab])

    def yn(name):
        return np.array([int(r[name] == "present") for r in tab])

    g = np.repeat(np.arange(20), 2)
    h = np.tile([1, 0], 20)
    y = yn("RC")
    assert np.array_equal(y, numeric("T2RC") < 360)
    f = yn("Female")
    noise = numeric("Ambient_Noise_dBA")
    distance = numeric("DistInit_m")
    time = numeric("Tim_rel_sunrise")
    first = numeric("Day") * 1440 + numeric("Hour") * 60 + numeric("Min")
    good = np.repeat((numeric("Month").reshape(-1, 2) == 5).all(1), 2)

    def lower(x):
        mat = x.reshape(-1, 2)
        mask = mat < mat[:, ::-1]
        return mask.ravel().astype(int)

    flags = {
        "female": f,
        "quieter": lower(noise),
        "closer": lower(distance),
        "sunrise": lower(time),
        "first": lower(first),
    }
    sig = {}
    for k, v in flags.items():
        ix = good if k == "first" else g >= 0
        sig[k] = au.conditional(g[ix], y[ix], v[ix], [h[ix]])
    assert sig["female"]["count"] == 792 and sig["female"]["hist"] == {
        4: 4,
        5: 28,
        6: 88,
        7: 172,
        8: 208,
        9: 172,
        10: 88,
        11: 28,
        12: 4,
    }
    for fields in (["quieter"], ["closer"], ["quieter", "closer"]):
        sig["fixed_" + "_".join(fields)] = au.conditional(g, y, f, [h, *[flags[j] for j in fields]])
    tests = {}
    for key in ("sighting", "response"):
        tails = []
        for i in range(len(f)):
            x = f.copy()
            z = y.copy()
            if key == "sighting":
                x[i] ^= 1
            else:
                z[i] ^= 1
            tails.append(au.conditional(g, z, x, [h])["tail"])
        tests[key] = {"min": min(tails), "max": max(tails), "over": sum(k > 0.05 for k in tails)}
    return {
        "stats": sig,
        "errors": tests,
        "predict": gain(g, y, np.column_stack([h, noise, distance, time]), f, g),
    }


def natural():
    rows = rc.read(
        "BehavouralObservation_data.csv",
        "8bd3e4034d173cc6e1f2f80d67e93da84c8dcc44ae01229419155d59f2265b0a",
    )
    g = np.array([int(r["Session_nr"]) for r in rows])
    y = np.array([int(r["Rain_call_presence"]) for r in rows])
    outer = np.array([r["ID"] for r in rows])

    def measure(k):
        return np.array([float(r[k]) for r in rows])

    f, p, m = [measure(k + "_YN_proportion") for k in ("Female", "Predator", "Male")]
    time = measure("Time_dec_block")
    expected = json.loads((au.HERE / "results.json").read_text())["observation"]
    rng = np.random.default_rng(489)
    out = {}
    for key, mask in [("all", g >= 0), ("four", np.bincount(g)[g] == 4)]:
        results = {}
        for label, x, c in [("female", f, p), ("predator", p, f)]:
            z = np.column_stack([x, x > 0])
            result = simulate(g[mask], y[mask], (c[mask] > 0).astype(int), z[mask], rng)
            check = expected[key][label]
            assert result["assignments"] == check["count"]
            assert np.isclose(result["observed"][1], check["observed"])
            assert abs(result["tail"][1] - check["tail"]) < 0.01
            results[label] = result
        results["predict"] = gain(
            g[mask], y[mask], np.column_stack([time, p, m])[mask], f[mask], outer[mask]
        )
        out[key] = results
    return out


def main():
    out = {"predator": predator(), "natural": natural()}
    (HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    return out
