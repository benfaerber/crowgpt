"""One vote per bird for the separation comparison, one per flock and sex for the rank test."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0396-live-and-replayed")]
import call_tables as ct  # isort: skip

import hashlib
import os
from collections import Counter, defaultdict

import numpy as np

DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()
import io
import zipfile
from datetime import date, timedelta
from itertools import product

SOURCE = DATA / "research" / "outside-raven-scolding"
HASHES = (
    "92880e7ecd51e5ee815fdcbfd62be89c9d9919cc4624afb3fd36dc9a81d2180a",
    "98ebd405e8733055a7d027dccfe2f23875171b640337742d4b239951b3e8aea0",
)


def read():
    with zipfile.ZipFile(SOURCE / "supporting.zip") as z:
        tabs = []
        for key, sha in zip(sorted(x for x in z.namelist() if x.endswith(".xlsx")), HASHES, strict=True):
            content = z.read(key)
            assert hashlib.sha256(content).hexdigest() == sha
            tabs.append(ct.sheets(io.BytesIO(content)))
    a = tabs[0]["all data"][1:]
    b = tabs[1]["Sheet1"][1:]
    assert len(a) == 105 and len(b) == 84
    rows = [r for r in b if "D" in r]
    assert len(rows) == 81 and all("I" not in r for r in b if "D" not in r)
    assert len({(r["A"], r["C"]) for r in a}) == len(a)
    assert len({(r["A"], r["C"]) for r in rows}) == len(rows)
    base = {date.fromisoformat(r["A"]) - timedelta(days=int(r["B"])) for r in a + rows}
    assert len(base) == 1
    assert all(0 <= float(r["I"]) <= 1 for r in a)
    assert all(float(r["I"]) >= 0 for r in rows)
    ids = sorted({r["C"] for r in a})
    assert len(ids) == 15
    ranks = {r["C"]: r["G"] for r in a}
    assert all(ranks[r["C"]] == r["G"] for r in a + rows)
    exposed = {
        (r["A"], r["B"])
        for r in tabs[1]["Sheet2"][1:]
        if r["B"] in ("Group A", "Group B") and r["A"] <= max(x["A"] for x in rows)
    }
    # After the merge both starting groups share one exposure.
    observed = {(r["A"], r["D"]) for r in rows}
    shared = {d for d, g in observed if g == "Group merged"}
    expanded = {(d, "Group merged" if d in shared else g) for d, g in exposed}
    assert observed == expanded
    return a, rows, ids


def win(x):
    return (x > 1.0e-10) + 0.5 * (abs(x) <= 1.0e-10)


def profile(seq):
    seq = sorted(seq, key=lambda r: r["A"])
    (trial,) = [r for r in seq if r["H"] == "separation"]
    assert len(seq) == 7 and len({(r["C"], r["D"], r["E"], r["G"]) for r in seq}) == 1
    when = int(trial["B"])
    s = float(trial["I"])
    late = np.array([int(r["B"]) > when for r in seq if r["H"] == "group"])
    z = np.array([float(r["I"]) for r in seq if r["H"] == "group"])
    assert len(z) == 6 and 2 <= late.sum() <= 4
    return {
        "group": trial["D"],
        "sex": trial["E"],
        "top": trial["G"] == "yes",
        "prior": int(sum(~late)),
        "zero": int(sum(z == 0)),
        "first_two": float(z[:2].mean()),
        "last_two": float(z[-2:].mean()),
        "rank": float(win(s - z).mean()),
        "prior_rank": float(win(s - z[~late]).mean()),
        "later_rank": float(win(s - z[late]).mean()),
        "fraction": s,
        "group_mean": float(z.mean()),
        "delta": float(s - z.mean()),
        "above_prior": bool(s > z[~late].mean()),
        "above_all": bool(s > z.max()),
        "ordinary_change": float(z[late].mean() - z[~late].mean()),
    }


def compare(values):
    """For each possible leader, fraction of other birds with a higher value, plus first-place credit."""
    a = np.array(values)
    assert len(a) > 1
    wins = win(a[None, :] - a[:, None])
    best = np.isclose(a, a.min(), rtol=0.0, atol=1e-10)
    return (wins.sum(1) - 0.5) / (len(a) - 1), best / best.sum()


def choice(profiles, key, sign=1):
    strata = defaultdict(list)
    for p in profiles:
        strata[p["group"], p["sex"]].append(p)
    scores = []
    first = []
    support = []
    for (g, sex), ps in sorted(strata.items()):
        assert sum(p["top"] for p in ps) == 1
        group = sorted(ps, key=lambda p: not p["top"])
        s, b = compare([sign * p[key] for p in group])
        scores.append(s)
        first.append(b)
        support.append(
            {
                "group": g,
                "sex": sex,
                "n": len(ps),
                "wins": float(s[0]),
                "first": float(b[0]),
                "top_minus_peers": float(group[0][key] - np.mean([p[key] for p in group[1:]])),
            }
        )
    null = np.array(list(product(*scores))).mean(1)
    assert abs(null.mean() - 0.5) < 1e-10
    high = int((null >= null[0] - 1e-10).sum())
    return {
        "score": float(null[0]),
        "first": float(sum(b[0] for b in first)),
        "strata": support,
        "orders": len(null),
        "at_least": high,
        "p": high / len(null),
    }


def trial_order(rows, key):
    x = np.array([float(r[key]) for r in rows])
    top = np.array([r["G"] == "yes" for r in rows])
    first = x == min(x)
    out = {"first": float(top[first].mean()), "tie": bool(first.sum() > 1)}
    if top.any() and not top.all():
        out["fraction"] = float(win(x[None, ~top] - x[top, None]).mean())
    return out


def latency(rows, ids, remove=None):
    groups = defaultdict(list)
    for r in rows:
        if r["C"] != remove:
            groups[r["D"], r["A"]].append(r)
    trial = {k: trial_order(v, "I") for k, v in groups.items()}
    by_code = [trial_order(v, "H") for v in groups.values()]
    mixed = [v["fraction"] for v in trial.values() if "fraction" in v]
    counts = Counter()
    leaders = Counter()
    for seq in groups.values():
        m = min(float(r["I"]) for r in seq)
        who = [ids.index(r["C"]) for r in seq if float(r["I"]) == m]
        for i in who:
            leaders[i] += 1 / len(who)
        for r in seq:
            counts[ids.index(r["C"])] += 1
    return {
        "trials": len(groups),
        "dates": len({k[1] for k in groups}),
        "top_first": float(sum(v["first"] for v in trial.values())),
        "ties": int(sum(v["tie"] for v in trial.values())),
        "mixed": len(mixed),
        "top_before_other": float(np.mean(mixed)),
        "first_by_order": float(sum(v["first"] for v in by_code)),
        "rank_by_order": float(np.mean([v["fraction"] for v in by_code if "fraction" in v])),
        "cohorts": {
            g: [
                len([k for k in trial if k[0] == g]),
                float(sum(v["first"] for k, v in trial.items() if k[0] == g)),
            ]
            for g in sorted({k[0] for k in trial})
        },
        "by_date": [[t[0], t[1], q["first"], q.get("fraction")] for t, q in sorted(trial.items())],
        "birds": [[counts[i], leaders[i]] for i in range(len(ids))],
    }


def paired_dates(seq):
    """Same sex, same original flock and same dates, with missing comparisons explicit."""
    samples = defaultdict(dict)
    top = set()
    for r in seq:
        if r["H"] != "group":
            continue
        samples[r["C"]][r["A"]] = float(r["I"])
        if r["G"] == "yes":
            top.add(r["C"])
    (who,) = top
    pairs = []
    for peer in sorted(set(samples) - top):
        common = sorted(set(samples[peer]) & set(samples[who]))
        if not common:
            pairs.append({"n": 0})
            continue
        d = np.array([samples[who][t] - samples[peer][t] for t in common])
        pairs.append(
            {
                "n": len(d),
                "win": float(win(d.mean())),
                "difference": float(d.mean()),
                "by_date": float(win(d).mean()),
            }
        )
    valid = [p for p in pairs if p["n"]]
    return {
        "comparisons": pairs,
        "n": len(valid),
        "wins": float(sum(p["win"] for p in valid)),
        "losses": sum(p["win"] == 0 for p in valid),
        "ties": sum(p["win"] == 0.5 for p in valid),
    }


def robustness(a, ids):
    strata = sorted({(r["D"], r["E"]) for r in a})
    match = [
        {"group": g, "sex": sex, **paired_dates([r for r in a if (r["D"], r["E"]) == (g, sex)])}
        for g, sex in strata
    ]
    trimmed = []
    for skip in sorted({r["A"] for r in a if r["H"] == "group"}):
        new = []
        for i in ids:
            rs = [r for r in a if r["C"] == i and r["H"] == "group" and r["A"] != skip]
            new.append(
                {
                    "sex": rs[0]["E"],
                    "group": rs[0]["D"],
                    "top": rs[0]["G"] == "yes",
                    "value": np.mean([float(r["I"]) for r in rs]),
                }
            )
        trimmed.append(choice(new, "value", -1)["first"])
    return {"matched": match, "omit_date_first": trimmed}


def main():
    a, b, ids = read()
    ps = [profile([r for r in a if r["C"] == i]) for i in ids]
    s = {
        k: choice(ps, k, -1 if k in ("group_mean", "fraction", "first_two", "last_two") else 1)
        for k in (
            "rank",
            "prior_rank",
            "later_rank",
            "delta",
            "group_mean",
            "fraction",
            "ordinary_change",
            "first_two",
            "last_two",
        )
    }
    tally = {}
    for top in (True, False):
        members = [p for p in ps if p["top"] == top]
        tally["top" if top else "others"] = {
            "n": len(members),
            "above_prior": sum(p["above_prior"] for p in members),
            "above_all": sum(p["above_all"] for p in members),
            "group_silent": sum(p["zero"] == 6 for p in members),
            "silent_but_calls": sum(p["zero"] == 6 and p["fraction"] > 0 for p in members),
            "mean_rank": float(np.mean([p["rank"] for p in members])),
        }
    dates = {r["A"] for r in b}
    events = {(r["A"], r["C"]) for r in b}
    shared = [r for r in a if r["H"] == "group" and r["A"] in dates]
    omitted = [latency(b, ids, i) for i in ids]
    return {
        "robustness": robustness(a, ids),
        "profiles": ps,
        "scores": s,
        "tally": tally,
        "latency": latency(b, ids),
        "omit_bird": [[z["trials"], z["top_first"], z["top_before_other"]] for z in omitted],
        "common_rows": len(shared),
        "mismatch": sum(((r["A"], r["C"]) in events) != (float(r["I"]) > 0) for r in shared),
        "passes": s["rank"]["score"] >= 0.75 and s["rank"]["p"] <= 0.05,
    }
