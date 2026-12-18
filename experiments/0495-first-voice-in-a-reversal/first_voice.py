import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0494-did-they-hear-it-before"))
import rule_log as rl  # isort: skip

from collections import Counter, defaultdict
from itertools import product
from math import comb

import numpy as np

Run = rl.Run

from fractions import Fraction


def select(record, label="confusing", kind="caller", early=True):
    rows = record.rows(label, early)
    if not rows:
        return []
    if kind == "all":
        return [q for q in rows if record.new(q)]
    if kind == "first":
        return [q for q in rows if record.new(q)][:1]
    seen = set()
    prior = [q for q in record.all if q.day < rows[0].day]
    key = "caller" if kind == "unique" else kind
    types = defaultdict(set)
    for q in rows:
        types[q.caller].add(q.sound)
    out = []
    for q in [*prior, *rows]:
        item = getattr(q, key)
        if item in seen:
            continue
        seen.add(item)
        if q.day != rows[0].day or not record.new(q):
            continue
        if key != "stem" and (not q.caller or q.caller.startswith("Unknown")):
            continue
        if kind == "unique" and len(types[q.caller]) != 1:
            continue
        assert q.changed == (label == "confusing")
        out.append(q)
    return out


def tally(r, label, kind, early):
    selected = select(r, label, kind, early)
    eligible = r.added(label, early)
    first_wait = next((q.time for q in eligible if not q.interrupt), None)
    before = [q for q in selected if first_wait is None or q.time <= first_wait]
    pos = [q for q in selected if q.trained]
    neg = [q for q in selected if not q.trained]
    a = sum(q.old_rule for q in pos)
    b = sum(q.old_rule for q in neg)
    z = 0.5 * (a / len(pos) + b / len(neg)) if pos and neg else None
    return {
        "id": r.code,
        "contrast": r.test[:2],
        "n": len(selected),
        "follows": a + b,
        "stay": [a, len(pos)],
        "interrupt": [b, len(neg)],
        "balanced": z,
        "before_feedback": [sum(q.old_rule for q in before), len(before)],
    }


def flips(delta):
    x = np.asarray(delta)
    extreme = sum(float(x @ a) >= float(x.sum()) - 1e-12 for a in product([-1, 1], repeat=len(x)))
    return [int(extreme), 2 ** len(x)]


def conditional(rows):
    """Exact distribution of sum of balanced accuracies conditional on the margins."""
    ways = Counter({Fraction(): 1})
    observed = Fraction()
    for r in rows:
        a, n = r["stay"]
        b, m = r["interrupt"]
        w = a + m - b
        observed += (Fraction(a, n) + Fraction(b, m)) / 2
        new = Counter()
        for j in range(max(0, w - m), min(w, n) + 1):
            t = (Fraction(j, n) + Fraction(m - (w - j), m)) / 2
            perms = comb(n, j) * comb(m, w - j)
            for s, k in ways.items():
                new[s + t] += k * perms
        ways = new
    return [sum(k for s, k in ways.items() if s >= observed), sum(ways.values())]


def report(rows, exact=False):
    ok = [r for r in rows if r["balanced"] is not None]
    scores = [r["balanced"] for r in ok]
    sums = {
        k: np.sum([r[k] for r in rows], axis=0, dtype=int).tolist()
        for k in ("n", "follows", "stay", "interrupt", "before_feedback")
    }
    out = {
        **sums,
        "listeners": len(rows),
        "eligible": len(ok),
        "mean": float(np.mean(scores)) if ok else None,
        "higher": sum(s > 0.5 for s in scores),
        "flip": flips(np.array(scores) - 0.5) if ok else None,
    }
    if exact and ok:
        out["conditional"] = conditional(ok)
    return out


def examine(records, label):
    out = {}
    for kind in ("caller", "unique", "pair", "stem", "first", "all", "selected_caller", "selected_all"):
        rows = [
            tally(r, label, kind.removeprefix("selected_"), not kind.startswith("selected"))
            for r in records
        ]
        out[kind] = {
            "summary": report(rows, kind in ("caller", "unique", "pair", "selected_caller")),
            "individual": rows,
        }
    v = out["caller"]["individual"]
    for k in ("DC", "TH", 1, 5):
        chosen = [r for r in v if (r["contrast"] == k if isinstance(k, str) else r["id"] != k)]
        out[str(k) if isinstance(k, str) else "omit_" + str(k)] = report(chosen, True)
    return out


def main():
    records, _, _ = rl.read()
    included = [r for r in records if r.rows("control")]
    out = {label: examine(included, label) for label in ("confusing", "control")}
    out["separate"] = [tally(r, "confusing", "caller", True) for r in records if r not in included]
    z = out["confusing"]["caller"]["summary"]
    assert z["n"] == 31 and z["eligible"] == 7
    out["passes"] = z["mean"] >= 0.75 and z["higher"] >= 6
    (HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    return out
