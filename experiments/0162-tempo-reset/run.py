"""Compare first vs final tempo for anticipating the next opening interval."""

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0160-rhythm-across-pauses"))
from order import summary
from sequences import consecutive, gap, groups, load, stable


def samples(files):
    for f in files:
        for x, y in zip(f["series"], f["series"][1:]):
            if min(x["n"], y["n"]) >= 4 and consecutive(x, y):
                yield f, x, y


def estimates(files):
    records = defaultdict(list)
    for r, x, y in samples(files):
        d = np.diff(x["a"]) * 10
        records[min(len(d), 7)].append(d[-1] - d[0])
    return {k: float(np.median(v)) for k, v in records.items()}


def check(files, corrections):
    metrics = defaultdict(lambda: defaultdict(list))
    for r, x, y in samples(files):
        for clock in ["a", "rise"]:
            a = np.diff(x[clock]) * 10
            b = np.diff(y[clock]) * 10
            p, q, z = a[0], a[-1], b[0]
            adj = corrections.get(min(len(a), 7), 0)
            stats = [
                p,
                q,
                z,
                b[-1],
                q - z,
                z - p,
                abs(q - z),
                abs(p - z),
                abs(q - adj - z),
                abs(q - z) - abs(p - z),
            ]
            for name, ok in [
                ("main", True),
                ("clean", x["clean"] and y["clean"]),
                ("stable", stable(x, y)),
                ("same", x["n"] == y["n"]),
                ("close", gap(x, y) <= 500),
                ("far", gap(x, y) > 500),
                ("match", stable(x, y) and x["n"] == y["n"]),
                ("rise", True),
            ]:
                if ok and ((name == "rise") == (clock == "rise")):
                    metrics[name][r["who"], r["rid"]].append(stats)
    out = {}
    for name, rows in metrics.items():
        data = [(w, len(v), np.mean(v, 0)) for (w, k), v in rows.items()]
        s = summary(data)
        for k, j in [("drop", 4), ("drift", 5), ("corrected", 8)]:
            s[k] = summary(
                [(w, n, [v[j] if j != 8 else v[j] - v[7]]) for w, n, v in data]
            )["delta"]
        out[name] = s
    return out


def main():
    g = dict(groups(load()))
    correction = estimates(g["train"])
    out = {"correction_ms": correction}
    for tag, files in g.items():
        out[tag] = check(files, correction)
        for key, s in out[tag].items():
            if key == "main" or tag == "test":
                print(
                    tag,
                    key,
                    s["people"],
                    s["pairs"],
                    np.round(s["means"][:4], 1),
                    np.round(s["drop"], 1),
                    np.round(s["delta"], 1),
                    np.round(s["corrected"], 1),
                )
    (HERE / "results.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
