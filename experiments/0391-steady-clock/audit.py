"""Independent enumeration of triples and unordered pairs from the table."""

import csv
import itertools
import json
import os
from collections import Counter, defaultdict
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
DATA = (
    Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()
    / "research"
    / "outside-coda-timing"
)
SECOND = 1000000


def read(name):
    with (DATA / name).open(encoding="utf8", newline="") as src:
        return list(csv.DictReader(src))


def key(r):
    return (r["REC"][:6], int(r["Whale"]), round(float(r["TsTo"]), 4), round(float(r["Duration"]), 4))


def clean(r):
    k = int(r["nClicks"]) - 1
    gaps = [Decimal(r[f"ICI{i}"]) for i in range(1, 41)]
    return (
        2 <= k <= 40
        and min(gaps[:k]) > 0
        and not any(gaps[k:])
        and abs(sum(gaps) - Decimal(r["Duration"])) <= Decimal("0.0001")
    )


def starts(marks, shared=None):
    voices = defaultdict(list)
    times = Counter(Decimal(r["TsTo"]) for r in marks)
    for r in marks:
        t = Decimal(r["TsTo"])
        ok = times[t] == 1 and clean(r) and (shared is None or key(r) in shared)
        voices[int(r["Whale"])].append((round(t * SECOND), ok))
    for who, seq in voices.items():
        seq.sort()
        for i in range(1, len(seq) - 1):
            (a, x), (b, y), (d, z) = seq[i - 1 : i + 2]
            if x and y and z and 2 * SECOND <= b - a <= 8 * SECOND and 2 * SECOND <= d - b <= 8 * SECOND:
                yield who, b, b - a, d - b


def observations(marks, shared):
    for (a, t, g, h), (b, u, i, k) in itertools.combinations(starts(marks, shared), 2):
        if a == b or abs(t - u) > SECOND:
            continue
        # Signed length of the intersection of the two changes in interval.
        width = max(0, min(max(g, h), max(i, k)) - max(min(g, h), min(i, k)))
        sign = (g - h) * (i - k)
        direction = 1 if sign > 0 else -1 if sign < 0 else 0
        yield Fraction(direction * width, SECOND), Fraction(direction + 1, 2)


def inventory():
    rows = read("later.csv")
    earlier = read("dialogues.csv")
    before = {r["REC"][:5] for r in earlier}
    dates = sorted({(int(r["Date"][-4:]), r["Tag"][:5]) for r in rows if r["Tag"][:5] in before})
    labels = {tag: i + 1 for i, (_, tag) in enumerate(dates)}
    rec = defaultdict(list)
    for r in rows:
        rec[labels.get(r["Tag"][:5], 0), r["Tag"], r["Bout"]].append(r)
    return rec, {key(r) for r in earlier}


def calculate(records, shared=None):
    days = defaultdict(list)
    for (d, tag, idx), rows in records.items():
        v = list(observations(rows, shared))
        if v:
            x, y = zip(*v, strict=True)
            days[d].append((len(x), mean(x), mean(y)))
    result = {}
    for d, vs in sorted(days.items()):
        count, v, w = zip(*vs, strict=True)
        result[d] = {
            "bouts": len(v),
            "n": sum(count),
            "mean": float(mean(v)),
            "agreement": float(mean(w)),
        }
    return result


def run():
    records, earlier = inventory()
    target = json.loads((HERE.parent / "0390-phase-errors" / "results.json").read_text())
    out = {}
    for name, table in [("all", calculate(records)), ("shared", calculate(records, earlier))]:
        dev = [v for k, v in table.items() if k]
        out[name] = {
            "days": len(dev),
            "bouts": sum(v["bouts"] for v in dev),
            "count": sum(v["n"] for v in dev),
            "gain": mean(v["mean"] for v in dev),
            "direction": mean(v["agreement"] for v in dev),
            "values": table,
        }
        if name == "all":
            for part in ("main", "additional"):
                item = target[part]
                for d, n, x, y in zip(
                    item["days"],
                    item["daily_n"],
                    item["gain"]["days"],
                    item["direction"]["days"],
                    strict=True,
                ):
                    independent = table[d]
                    assert (
                        independent["n"] == n
                        and abs(independent["mean"] - x) < 1e-12
                        and abs(independent["agreement"] - y - 0.5) < 1e-12
                    )
            assert item["bouts"] == table[0]["bouts"] and target["main"]["bouts"] == out[name]["bouts"]
    return out


if __name__ == "__main__":
    print({k: v["gain"] for k, v in run().items()})
