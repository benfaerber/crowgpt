import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0524-whose-voice-overlaps"))
import collisions as co  # isort: skip
import numpy as np

Run = co.Run

import itertools
from collections import defaultdict


def prepare(a, b):
    files = defaultdict(list)
    for k, r in enumerate(a + b):
        files[r["video_stem"]].append(
            (r["event_onset_sec"] * 1000, r["event_offset_sec"] * 1000, r["vocalizer_idx"], r["id"], k)
        )
    return list(files.values())


def select(file, padding=10, order="long", distinct=False, touch=False, rounded=True):
    rows = [(round(a), round(b), h, s, k) for a, b, h, s, k in file] if rounded else file

    def key(q):
        a, b, _h, s, _k = q
        primary = {"long": a - b, "short": b - a, "early": a}[order]
        return primary, a, s

    kept = []
    for a, b, h, s, k in sorted(rows, key=key):
        for u, v, c, _ in kept:
            if distinct and h == c:
                continue
            overlap = min(v, b) - max(a, u) + 2 * padding
            if overlap > 0 or touch and overlap == 0:
                break
        else:
            kept.append((a, b, h, k))
    return [k for a, b, h, k in kept]


def confusion(true_drop, pred_drop):
    t = pred_drop & true_drop
    fp = pred_drop & ~true_drop
    fn = ~pred_drop & true_drop
    return {
        "n": len(true_drop),
        "actual_drop": int(true_drop.sum()),
        "match_drop": int(t.sum()),
        "extra_drop": int(fp.sum()),
        "missed_drop": int(fn.sum()),
        "sensitivity": float(t.sum() / true_drop.sum()) if true_drop.any() else None,
        "precision": float(t.sum() / pred_drop.sum()) if pred_drop.any() else None,
    }


def fit(files, n, **opts):
    predicted = np.ones(n, bool)
    for f in files:
        predicted[select(f, **opts)] = False
    return predicted


def next_switch(rows):
    # Descriptive next marked onset within one second of the previous onset.
    x = sorted((r["video_stem"], r["event_onset_sec"], r["vocalizer_idx"]) for r in rows)
    v = [i != j for (s, u, i), (t, w, j) in itertools.pairwise(x) if s == t and 0 < w - u <= 1]
    return [int(sum(v)), len(v)]


def role_summary(rows, actual, group, ch):
    tab = []
    for g in sorted(set(group)):
        pairs = {}
        for h in sorted(set(ch[group == g])):
            ok = (group == g) & (ch == h)
            duration = np.array([1000 * (r["event_offset_sec"] - r["event_onset_sec"]) for r in rows])
            pairs[str(h)] = {
                "n": int(ok.sum()),
                "omitted": int((ok & actual).sum()),
                "median_ms": [float(np.median(duration[q])) for q in (ok, ok & ~actual, ok & actual)],
            }
        selected = [r for r, m in zip(rows, group == g, strict=True) if m]
        kept = [r for r, m in zip(rows, (group == g) & ~actual, strict=True) if m]
        tab.append(
            {"speakers": pairs, "switch_all": next_switch(selected), "switch_kept": next_switch(kept)}
        )
    return tab


def main():
    a, b = co.tables()
    rows = a + b
    files = prepare(a, b)
    actual = np.arange(len(rows)) >= len(a)
    groups = np.array([r["experiment"] for r in rows])
    ch = np.array([r["vocalizer_idx"] for r in rows])
    opts = {
        "plan": {},
        "early": {"order": "early"},
        "short": {"order": "short"},
        "distinct": {"distinct": True},
        "raw": {"padding": 0},
        "five": {"padding": 5},
        "twenty": {"padding": 20},
        "touch": {"touch": True},
        "float": {"rounded": False},
    }
    results = {}
    with Run("0527 Selection rules", ["compare"]).stage("compare") as st:
        for i, (key, args) in enumerate(opts.items()):
            pred = fit(files, len(rows), **args)
            results[key] = {
                "total": confusion(actual, pred),
                "groups": [
                    confusion(actual[groups == g], pred[groups == g]) for g in sorted(set(groups))
                ],
            }
            if key == "plan":
                results[key]["individuals"] = []
                for g in sorted(set(groups)):
                    by = []
                    for h in sorted(set(ch[groups == g])):
                        use = (groups == g) & (ch == h)
                        by.append([int(h), confusion(actual[use], pred[use])])
                    results[key]["individuals"].append(by)
            st.update(i + 1, len(opts))
    results["passes"] = all(
        g["sensitivity"] >= 0.9 and g["precision"] >= 0.9 for g in results["plan"]["groups"][:2]
    )
    results["behavior"] = role_summary(rows, actual, groups, ch)
    (HERE / "results.json").write_text(json.dumps(results, allow_nan=False, indent=1) + "\n")
    return results
