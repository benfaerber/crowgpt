"""Compare blocks in actual chronological order, keeping the recorder and file fixed."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0449-counting-voices")]
import voice_sets as vs  # isort: skip
import numpy as np

Run = vs.Run


from collections import Counter, defaultdict
from itertools import combinations

GROUPS = {"main": (15, 0), "five": (5, 0), "eight": (8, 0), "offset": (15, 7)}


def scores(d, p):
    rows = defaultdict(list)
    labels = []
    for file, stem in enumerate(np.unique(d["stem"])):
        use = np.flatnonzero(d["stem"] == stem)
        assert np.all(np.diff(d["start"][use]) > 0)
        labels, m = vs.scores(d, p, use, "background")
        invalid = ~d["pre_valid"][use]
        j = labels.index("pre")
        m[invalid, :, j] = m[:, invalid, j] = np.nan
        for key, (n, offset) in GROUPS.items():
            for start in range(offset, len(use) - n + 1, n):
                ix = use[start : start + n]
                x, y = np.triu_indices(n, 1)
                vals = m[x + start, y + start].mean(0)
                r = {k: float(c) for k, c in zip(labels, vals, strict=True) if np.isfinite(c)}
                assert ("pre" in r) == bool(d["pre_valid"][ix].all())
                span = (d["end"][ix[-1]] - d["start"][ix[0]]) / 1.0e6
                longest = (d["start"][ix[1:]] - d["end"][ix[:-1]]).max() / 1.0e6
                r.update(span=float(span), longest=float(longest))
                freq = Counter(d["name"][ix])
                repeats = sum(v * (v - 1) // 2 for v in freq.values())
                rows[key].append(
                    {
                        "file": file,
                        "start": start,
                        "count": len(freq),
                        "repeats": repeats,
                        "freq": sorted(freq.values(), reverse=True),
                        "measure": r,
                    }
                )
    return rows, labels + ["span", "longest"]


def compare(rows, keys, mode="count"):
    bg = mode == "background"
    methods = keys if bg else [k for k in keys if k != "pre"]
    by_file = defaultdict(list)
    disputes = defaultdict(list)
    for a, b in combinations(rows, 2):
        if a["file"] != b["file"]:
            continue
        if mode.startswith("density"):
            if mode == "density_same" and a["count"] != b["count"]:
                continue
            if mode == "density_different" and a["count"] == b["count"]:
                continue
            direction = np.sign(a["repeats"] - b["repeats"])
        else:
            direction = np.sign(b["count"] - a["count"])
        if not direction:
            continue
        if mode == "solo" and min(a["count"], b["count"]) > 1:
            continue
        if mode == "two_three" and {a["count"], b["count"]} != {2, 3}:
            continue
        if bg and ("pre" not in a["measure"] or "pre" not in b["measure"]):
            continue
        x, y = a["measure"], b["measure"]
        if mode == "similar" and max(x["span"], y["span"]) >= 2 * min(x["span"], y["span"]):
            continue
        diff = direction * np.array([y[k] - x[k] for k in methods])
        u = vs.fl.ms.win(diff)
        by_file[a["file"]].append(u)
        if abs(u[methods.index("span")] - u[methods.index("first")]) == 1:
            disputes[a["file"]].append(u[methods.index("first")])
    out = {
        "comparisons": sum(map(len, by_file.values())),
        "files": len(by_file),
        "first_vs_span": {
            "conflicts": sum(map(len, disputes.values())),
            "files": len(disputes),
            "first_wins": int(sum(map(sum, disputes.values()))),
        },
    }
    if by_file:
        means = np.stack([np.mean(t, 0) for t in by_file.values()])
        out["scores"] = dict(zip(methods, means.mean(0).tolist(), strict=True))
        out["file_scores"] = [
            {
                "file": k,
                "n": len(v),
                "first": float(q[methods.index("first")]),
                "span": float(q[methods.index("span")]),
            }
            for (k, v), q in zip(by_file.items(), means, strict=True)
        ]
    return out


def run(site, p):
    d = vs.load(site)
    assert not set(d["sha"]) & set(vs.fx.wa.nm.voice.read()["sha"])
    by_size, methods = scores(d, p)
    result = {}
    for k, rows in by_size.items():
        q = {
            t: compare(rows, methods, t)
            for t in (
                "count",
                "two_three",
                "solo",
                "density",
                "density_same",
                "density_different",
                "background",
                "similar",
            )
        }
        q["blocks"] = len(rows)
        q["span_seconds"] = np.quantile(
            [r["measure"]["span"] for r in rows], [0, 0.25, 0.5, 0.75, 1]
        ).tolist()
        q["sizes"] = dict(sorted(Counter(r["count"] for r in rows).items()))
        result[k] = q
    result["passes"] = result["main"]["count"].get("scores", {}).get("first", 0) >= 0.75
    return result, by_size
