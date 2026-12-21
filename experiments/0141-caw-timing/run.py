"""Timing within a file and within a train. All times reported in milliseconds."""

import argparse
import json
import pickle
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "0138-caw-endings"))
from endings import aggregate, records, score, summary, trains
from recover import HERE, OLD, OUT
from scan import MAIN


def measure(ts):
    by_file = defaultdict(list)
    obs = defaultdict(list)

    def add(t, key, value):
        obs[key].append((t.who, value))

    for t in ts:
        by_file[t.rid].append(t)
        x = t.x
        if len(x) < 4:
            continue
        marks = {
            "onset": x[:, 0],
            "midpoint": x[:, :2].mean(1),
            "offset": x[:, 1],
            "peak": x[:, 2],
        }
        for k, m in marks.items():
            delta = np.diff(m) * 10
            add(t, k + "_last", delta[-1] - delta[-2])
            add(t, k + "_first", delta[0] - delta[1])
            add(t, k + "_last_longer", 0.5 + 0.5 * np.sign(delta[-1] - delta[-2]))
            if t.regular and t.similar:
                add(t, k + "_last_clean", delta[-1] - delta[-2])
            if len(x) >= 5:
                rest = 10 * (x[1:, 0] - x[:-1, 1])
                base = delta - rest
                # E[Var(base+permuted gap)] = Var(base)+Var(gap).
                expected = np.sqrt(np.var(base) + np.var(rest))
                add(t, k + "_jitter", delta.std())
                add(t, k + "_shuffled_rms", expected)
                add(t, k + "_compensation", expected - delta.std())
                add(t, k + "_variance_diff", expected**2 - delta.var())

    for group in by_file.values():
        for a, b in combinations(group, 2):
            s, l = sorted([a, b], key=lambda t: len(t.x))
            n = len(s.x)
            if n == len(l.x) or n > 4:
                continue
            x, y = s.x, l.x
            for key, val in [
                ("width", x[0, 6] - y[0, 6]),
                ("duration", x[0, 5] - y[0, 5]),
                ("interval", x[1, 0] - x[0, 0] - y[1, 0] + y[0, 0]),
                ("gap", x[1, 0] - x[0, 1] - y[1, 0] + y[0, 1]),
            ]:
                add(s, f"{n}_{key}", val * 10)
                if s.similar and l.similar and s.regular and l.regular:
                    add(s, f"{n}_{key}_clean", val * 10)
                if min(s.flank, l.flank) >= 175 and abs(x[0, 3] - y[0, 3]) <= 2:
                    add(s, f"{n}_{key}_matched", val * 10)
    result = {
        "trains": len(ts),
        "files": len(by_file),
        "people": len({t.who for t in ts}),
        "counts": dict(Counter(len(t.x) for t in ts)),
    }
    for key, pairs in obs.items():
        who, values = zip(*pairs)
        result[key] = dict(
            rows=len(pairs),
            **summary(aggregate(who, values), 0.5 if key.endswith("_longer") else 0),
        )
    return result


def new_records():
    for f in sorted(OUT.glob("*.pkl")):
        with f.open("rb") as s:
            yield pickle.load(s)


def evaluate(rows, extra=False):
    groups = defaultdict(list)
    counts = Counter()
    held = []
    for r in rows:
        media = r.get("media", "original")
        key = "video" if media == "video" else r["species"]
        if key not in ("video", MAIN, "common-raven", "hooded-crow", "carrion-crow"):
            continue
        counts[key] += 1
        group = list(trains(r, minimum=2))
        groups[key].extend(group)
        if extra and r["half"] and key == MAIN:
            held.extend(t for t in group if len(t.x) >= 3)
    result = {}
    for key, ts in groups.items():
        print("measuring", key, len(ts), flush=True)
        result[key] = dict(indexed=counts[key], **measure(ts))
    if extra:
        m = np.load(OLD / "model.npz")
        result["replication"] = score(held, m["full"], m["core"])
        result["video_replication"] = score(
            [t for t in groups["video"] if len(t.x) >= 3], m["full"], m["core"]
        )
    return result


def holm(data):
    keys = ("2_width", "2_interval", "onset_variance_diff", "onset_last")
    tests = sorted((data[k]["p"], k) for k in keys)
    current = 0
    adjusted = {}
    for i, (p, k) in enumerate(tests):
        current = max(current, p * (4 - i))
        adjusted[k] = min(1, current)
    return adjusted


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        result = {
            "test": evaluate(records(1, False)),
            "extra": evaluate(new_records(), True),
        }
        result["holm"] = holm(result["test"][MAIN])
        dest = HERE / "results.json"
    else:
        result = {"dev": evaluate(records(0))}
        dest = OUT / "dev.json"
    dest.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
