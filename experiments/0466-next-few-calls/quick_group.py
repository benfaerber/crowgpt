"""No test names for marking the end of a run, except in the informed control."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import unnamed as un  # isort: skip
import numpy as np

mn = un.mn
ik = un.ik

import json
from collections import Counter

RULES = {
    "first": (1, 0),
    "five": (5, 2),
    "three": (3, 2),
    "ten": (10, 2),
    "short": (5, 0.5),
    "long": (5, 5),
    "uncapped": (5, np.inf),
}


def window(i, files, times, size, gap):
    j = i + 1
    while (
        j < min(i + size, len(times))
        and files[j] == files[i]
        and times[j] - times[j - 1] <= gap
        and times[j] - times[i] <= 3 * gap
    ):
        j += 1
    return np.arange(i, j)


def decide(p, rows):
    """Return identity column, three scores, and group size for every anchor including unknown."""
    v = p[rows]
    avg = v.mean(0)
    hi = v.max(1)
    return int(avg.argmax()), [float(np.median(hi)), float(hi.mean()), float(avg.max()), len(rows)]


def measure(d, method, site):
    dates = np.unique(d["date"])
    out = {}
    extra = method == "voice"
    rng = np.random.default_rng(46611 if site == "A" else 46612)
    for j, day in enumerate(dates[1:], 1):
        a = np.flatnonzero((d["date"] < day) & (d["name"] != un.UNKNOWN))
        b = np.flatnonzero(d["date"] == day)
        enrolled, p = mn.fit(d, a, b, method)
        # Only file and onset information, available even when there is no name.
        files, times = d["stem"][b], d["start"][b]
        windows = {
            k: [window(i, files, times, n, g * 1e6) for i in range(len(b))]
            for k, (n, g) in RULES.items()
            if extra or k == "five"
        }
        if extra:
            # Shuffle the other members, keeping each focal event and group size.
            windows["shuffled"] = [
                np.r_[i, rng.choice(np.flatnonzero(np.arange(len(b)) != i), len(z) - 1, replace=False)]
                for i, z in enumerate(windows["five"])
            ]
        decisions = {k: [decide(p, ix) for ix in windows[k]] for k in windows}
        # Names only enter here, for evaluation and the explicitly informed check.
        query = d["name"][b]
        if extra:
            windows["informed"] = [np.flatnonzero(query[i:] == q)[:5] + i for i, q in enumerate(query)]
            decisions["informed"] = [decide(p, ix) for ix in windows["informed"]]
        first = {q: int(np.flatnonzero(query == q)[0]) for q in np.unique(query) if q != un.UNKNOWN}
        for k, picks in decisions.items():
            all_cases = []
            by_name = {}
            for i, (idx, vals) in enumerate(picks):
                q = query[i]
                if q == un.UNKNOWN:
                    continue
                rows = windows[k][i]
                other = query[rows[1:]]
                row = {
                    "known": q in enrolled,
                    "right": q == enrolled[idx],
                    "first": vals[0],
                    "mean": vals[1],
                    "max_mean": vals[2],
                    "calls": vals[3],
                    "span": int(times[rows[-1]] - times[i]) / 1e6,
                    "same": int((other == q).sum()),
                    "unknown": int((other == un.UNKNOWN).sum()),
                }
                if first[q] == i:
                    by_name[q] = row
                all_cases.append(row)
            out.setdefault(k, []).append(
                {"date": j, "rows": [by_name[q] for q in sorted(by_name)], "all": all_cases}
            )
    return out


def quality(rows, key="first"):
    extra = sum(t["calls"] - 1 for t in rows)
    name = sum(t["same"] for t in rows)
    unk = sum(t["unknown"] for t in rows)
    v = {
        "used": len(rows),
        "sizes": dict(sorted(Counter(t["calls"] for t in rows).items())),
        "extra": extra,
        "same": name,
        "unknown": unk,
        "wrong": extra - name - unk,
    }
    for known in (True, False):
        sel = [t for t in rows if t["known"] == known]
        v["known" if known else "new"] = {
            "n": len(sel),
            "right": sum(bool(t["right"]) for t in sel),
            "accepted": sum(int(t[key] >= 0.5) for t in sel),
            "right_accepted": sum(int(t[key] >= 0.5 and t["right"]) for t in sel),
        }
    return v


def score(days, key, site):
    rng = np.random.default_rng(44301 if site == "A" else 44302)
    return ik.criterion(days, key, rng, mn.DRAWS)


def run(site):
    d = un.all_marks(site)
    prior = json.loads((ik.HERE / "results.json").read_text())[site]["voice"]
    tests = measure(d, "voice", site)
    ac = {}
    vec = {}
    for method in ("level", "length", "background"):
        tests[method] = measure(d, method, site)["five"]
    for k, v in tests.items():
        r, s = score(v, "first", site)
        vec[k] = s
        ac[k] = {
            "test": r,
            "anchors": quality([row for day in v for row in day["rows"]]),
            "all": quality([row for day in v for row in day["all"]]),
        }
    for k in ("mean", "max_mean", "calls", "span"):
        r, s = score(tests["five"], k, site)
        ac[k] = {"test": r}
        vec[k] = s
        if k in ("mean", "max_mean"):
            ac[k]["anchors"] = quality([row for day in tests["five"] for row in day["rows"]], k)
    ac["first_delta"] = ik.summary(vec["five"] - vec["first"])
    assert ac["first"]["test"] == prior["test"]
    for y in ("known", "new"):
        z = ac["first"]["anchors"][y]
        assert all(prior["known" if y == "known" else "novel"][k] == n for k, n in z.items())
    return ac, vec


def both():
    out = {}
    groups = []
    job = un.wa.Run("0466 Predict from runs", list("AB"))
    for site in "AB":
        with job.stage(site):
            out[site], z = run(site)
            groups.append(z)
    comb = out["combined"] = {k: ik.summary((groups[0][k] + groups[1][k]) / 2) for k in groups[0]}
    comb["first_delta"] = ik.summary(np.mean([z["five"] - z["first"] for z in groups], 0))
    out["passes"] = (
        comb["five"]["score"] >= 0.65
        and comb["five"]["p"] <= 0.05
        and comb["first_delta"]["score"] > 0
        and all(out[s]["five"]["test"]["score"] >= 0.60 for s in "AB")
    )
    return out
