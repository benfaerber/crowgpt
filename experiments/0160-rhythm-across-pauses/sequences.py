"""Collect runs in time order from the frozen 0138 and 0141 event caches."""

import pickle
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / f) for f in ["0138-caw-endings", "0141-caw-timing"]]
import recover
import scan
from endings import trains

OUT = scan.DATA / "experiments" / HERE.name
MAIN = scan.MAIN


def collect(r):
    series = []
    for t in trains(r, minimum=2):
        z = t.x
        a, b = z[:, 0].astype(int), z[:, 1].astype(int)
        start = np.searchsorted(r["x"][:, 0], a[0])
        e = r["env"]
        rise = np.array(
            [u + np.argmax(e[u:v] >= e[u:v].max() - 6) for u, v in zip(a, b)]
        )
        prob = 10 ** z[:, 18:]
        spectrum = prob.mean(0)
        series.append(
            {
                "i": int(start),
                "n": len(z),
                "a": a,
                "b": b,
                "rise": rise,
                "peak": z[:, 2],
                "spectrum": spectrum / spectrum.sum(),
                "level": z[:, 3],
                "w6": z[:, 6],
                "quality": t.quality,
                "flank": t.flank,
                "regular": t.regular,
                "similar": t.similar,
                "clean": bool(
                    t.similar and t.regular and t.quality >= 0.8 and t.flank >= 170
                ),
            }
        )
    return series


def extract():
    out = []
    files = sorted(scan.OUT.glob("[0-9]*.pkl")) + sorted(recover.OUT.glob("*.pkl"))
    with scan.Run("0160 ordered sequences", ["extract"]).stage("extract") as stage:
        for i, f in enumerate(files, 1):
            if i % 500 == 0 or i == len(files):
                stage.update(i, len(files))
            r = pickle.loads(f.read_bytes())
            series = collect(r)
            if series:
                pop = (
                    "video"
                    if r.get("media") == "video"
                    else "recovered"
                    if "media" in r
                    else "test"
                    if r["half"]
                    else "train"
                )
                out.append(
                    {
                        "who": r["who"],
                        "rid": r["id"],
                        "group": pop,
                        "species": r["species"],
                        "series": series,
                    }
                )
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "series.pkl").write_bytes(pickle.dumps(out))
    return out


def load():
    return pickle.loads((OUT / "series.pkl").read_bytes())


def groups(data):
    for group in ("train", "test", "recovered", "video"):
        yield (
            group,
            [
                r
                for r in data
                if r["group"] == group and (group == "video" or r["species"] == MAIN)
            ],
        )
    for species in scan.SPECIES[1:]:
        yield (
            species,
            [r for r in data if r["group"] != "video" and r["species"] == species],
        )


def consecutive(x, y):
    return x["i"] + x["n"] == y["i"]


def stable(x, y):
    return (
        np.sqrt(x["spectrum"] * y["spectrum"]).sum() >= 0.9
        and abs(x["level"].mean() - y["level"].mean()) <= 4
    )


def gap(x, y):
    return y["a"][0] - x["b"][-1]


if __name__ == "__main__":
    for tag, rows in groups(extract()):
        print(
            tag,
            len(rows),
            sum(len(r["series"]) for r in rows),
            sum(len(r["series"]) >= 3 for r in rows),
        )
