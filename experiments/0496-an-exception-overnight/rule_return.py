import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0495-first-voice-in-a-reversal"))
import first_voice as fv  # isort: skip
from collections import defaultdict

import numpy as np

rl = fv.rl


def first(rows, key="stem"):
    seen = set()
    out = []
    for q in rows:
        label = getattr(q, key)
        if label not in seen:
            seen.add(label)
            out.append(q)
    return out


def matched(rows, back, changed, span=10):
    """Closest in trial number, no reuse, no matching on a decision."""
    rank = {q: i for i, q in enumerate(back)}
    options = []
    for q in rows:
        if q.stem not in changed:
            continue
        for t in rows:
            if t.stem in changed or t.trained != q.trained:
                continue
            gap = abs(rank[t] - rank[q])
            if gap <= span:
                options.append((gap, rank[q], rank[t]))
    used = set()
    for _, i, j in sorted(options):
        if i not in used and j not in used:
            used.update([i, j])
    return [back[i] for i in sorted(used)]


def table(rows, changed):
    cells = defaultdict(list)
    for q in rows:
        cells[q.trained, q.stem in changed].append(int(not q.old_rule))
    out = {}
    parts = []
    for pos, key in [(True, "interrupt"), (False, "wait")]:
        a = cells[pos, True]
        b = cells[pos, False]
        delta = sum(a) / len(a) - sum(b) / len(b) if a and b else None
        out[key] = {"changed": [sum(a), len(a)], "stable": [sum(b), len(b)], "delta": delta}
        if delta is not None:
            parts.append(delta)
    out["delta"] = sum(parts) / 2 if len(parts) == 2 else None
    return out


def memory(now, last):
    by_voice = defaultdict(lambda: defaultdict(list))
    for q in now:
        prev = last[q.stem]
        by_voice[prev.changed, q.trained, q.caller][not prev.old_rule].append(int(not q.old_rule))
    out = {}
    for changed, group in ((True, "exception"), (False, "stable")):
        cells = []
        for (choice, trained, name), v in by_voice.items():
            if changed != choice or not v[True] or not v[False]:
                continue
            a, b = v[True], v[False]
            cells.append(
                {
                    "positive": trained,
                    "previous_error": [sum(a), len(a)],
                    "previous_correct": [sum(b), len(b)],
                    "delta": sum(a) / len(a) - sum(b) / len(b),
                }
            )
        out[group] = {
            "cells": cells,
            "delta": float(np.mean([v["delta"] for v in cells])) if cells else None,
        }
    return out


def survey(r):
    before = r.rows("confusing")
    initial = r.rows("confusing", True)
    after = r.rows("return-to-normal")
    assert (after[0].day - before[0].day).days == 1
    assert all(not q.changed for q in after)
    last = {q.stem: q for q in before}
    assert all(q.changed == last[q.stem].changed for q in before)
    changed = {q.stem for q in last.values() if q.changed}
    early = {q.stem for q in initial}
    shared = set(last) & {q.stem for q in after}
    assert shared <= early
    common = [q for q in after if q.stem in shared]
    current = first(common)
    later = repeats(common)
    v = {
        "first": current,
        "later": later,
        "all": common,
        "matched": matched(current, after, changed),
        "first_50": [q for q in after[:50] if q.stem in shared],
        "first_voice_type": first(common, "pair"),
        "day_before_first": first([q for q in before if q.stem in shared]),
        "day_before_last": [last[q.stem] for q in current],
        "initial_first": first([q for q in initial if q.stem in shared]),
        "initial_last": first([q for q in reversed(initial) if q.stem in shared]),
    }
    tests = {k: table(rows, changed) for k, rows in v.items()}
    return {
        "id": r.code,
        "n": len(current),
        "changed": len(changed & shared),
        "contrast": r.test[:2],
        "goal": r.goal,
        "primary": bool(r.rows("control"))
        and len(changed & shared) >= 50
        and tests["first"]["delta"] is not None,
        "tests": tests,
        "previous": memory(current, last),
    }


def repeats(rows):
    seen = set()
    out = []
    for q in rows:
        if q.stem in seen:
            out.append(q)
        seen.add(q.stem)
    return out


def report(x):
    u = [v for v in x if v is not None]
    if not u:
        return {"n": 0}
    return {
        "n": len(u),
        "pos": sum(s > 1e-12 for s in u),
        "mean": float(np.mean(u)),
        "flip": fv.flips(u),
    }


def combined(rows):
    out = {}
    for method in rows[0]["tests"]:
        seen = [r["tests"][method] for r in rows]
        total = report([r["delta"] for r in seen])
        for key in ("interrupt", "wait"):
            cells = [r[key] for r in seen]
            parts = report([u["delta"] for u in cells])
            for label in ("changed", "stable"):
                parts[label] = np.sum([u[label] for u in cells], axis=0).tolist()
            total[key] = parts
        out[method] = total
    for name in ("initial_first", "initial_last", "day_before_first", "day_before_last", "later"):
        out["minus_" + name] = report(
            [
                t["first"]["delta"] - t[name]["delta"]
                for r in rows
                if (t := r["tests"])[name]["delta"] is not None and t["first"]["delta"] is not None
            ]
        )
    for name in ("exception", "stable"):
        per = [r["previous"][name] for r in rows]
        out["previous_" + name] = {
            **report([u["delta"] for u in per]),
            "cells": sum(len(u["cells"]) for u in per),
        }
    return out


def main():
    records, _, _ = rl.read()
    rows = [survey(r) for r in records]
    selected = [r for r in rows if r["primary"]]
    assert len(selected) == 5
    summary = combined(selected)
    delta = summary["first"]
    out = {
        "primary": summary,
        "passes": delta["mean"] >= 0.1 and delta["pos"] == 5,
        "other_two": combined([r for r in rows if r["changed"] < 50]),
        "records": rows,
    }
    (HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    return out
