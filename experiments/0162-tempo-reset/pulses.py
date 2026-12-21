"""Separate onset detector using only earlier sound to select the upcoming pair."""

import json
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / q)
    for q in ["0160-rhythm-across-pauses", "0143-predict-the-pause"]
]
from order import summary
from sequences import MAIN, OUT, scan
from stream import candidates


def extract():
    rows = []
    files = sorted(scan.OUT.glob("[0-9]*.pkl"))
    with scan.Run("0162 trailing detector", ["pulses"]).stage("pulses") as stage:
        for i, f in enumerate(files, 1):
            if i % 500 == 0 or i == len(files):
                stage.update(i, len(files))
            r = pickle.loads(f.read_bytes())
            if r["species"] not in [MAIN, "common-raven"]:
                continue
            t, v, _ = candidates(r["env"])
            ok = np.zeros(len(t), bool)
            for a, b, p in r["det"]:
                if p >= 0.5:
                    ok |= (a * 100 <= t + 9) & (t + 9 < b * 100)
            rows.append((r["who"], r["id"], r["half"], r["species"], t, v, ok))
    (OUT / "pulses.pkl").write_bytes(pickle.dumps(rows))
    return rows


def segment(row, limit):
    who, rid, _half, _species, t, v, ok = row
    breaks = np.r_[0, 1 + np.flatnonzero(np.diff(t) > limit), len(t)]
    for i, j, k in zip(breaks, breaks[1:], breaks[2:]):
        if j - i < 4 or k - j < 2 or t[i] < 151 + limit:
            continue
        if np.min(np.diff(t[i:j])) < 30 or t[j + 1] - t[j] < 30:
            continue
        if np.ptp(v[i:j]) > 10 or abs(v[j + 1] - v[j]) > 8:
            continue
        yield (
            who,
            rid,
            j - i,
            int(t[i + 1] - t[i]),
            int(t[j - 1] - t[j - 2]),
            int(t[j + 1] - t[j]),
            bool(ok[i : j + 2].all()),
        )


def results(data):
    files = defaultdict(list)
    for w, f, n, a, b, y, c in data:
        files[w, f].append([a, b, y, b - y, y - a, abs(b - y) - abs(a - y)])
    if not files:
        return {}
    rows = [(w, len(v), 10 * np.mean(v, 0)) for (w, f), v in files.items()]
    out = summary(rows)
    out["drop"] = summary([(w, n, [x[3]]) for w, n, x in rows])["delta"]
    return out


if __name__ == "__main__":
    rows = (
        extract()
        if "--extract" in sys.argv
        else pickle.loads((OUT / "pulses.pkl").read_bytes())
    )
    out = {}
    for tag, kind, half in [
        ("train", MAIN, 0),
        ("test", MAIN, 1),
        ("raven", "common-raven", None),
    ]:
        files = [r for r in rows if r[3] == kind and (half is None or r[2] == half)]
        for limit in [95, 120, 150]:
            pairs = [p for r in files for p in segment(r, limit)]
            for check in (False, True):
                res = results([p for p in pairs if not check or p[-1]])
                if not res:
                    continue
                key = f"{tag}_{limit}" + ("_species" if check else "")
                out[key] = res
                print(
                    key,
                    res["pairs"],
                    res["people"],
                    np.round(res["means"][:3], 1),
                    np.round(res["drop"], 1),
                    np.round(res["delta"], 1),
                )
    (HERE / "pulses.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
