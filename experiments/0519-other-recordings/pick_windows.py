import csv
import json
import math
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0517-which-channel-agrees"))
import agree as ag  # isort: skip
import numpy as np

SR = ag.SR
ROOT = ag.bp.ROOT.parent / "outside-pair-vibration"
OUT = ag.bp.tc.DATA / "experiments" / HERE.name


def stem(name):
    return Path(name).stem.removesuffix("_allchannels").removesuffix("_annotations").lower()


def exclusions():
    with (ag.bp.ROOT / "birdlist.csv").open() as f:
        skip = {stem(r["Filenameh5"]) for r in csv.DictReader(f)}
    with zipfile.ZipFile(ag.bp.ROOT / "annotations.zip") as f:
        skip.update(stem(k) for k in f.namelist() if k.endswith(".csv"))
    assert len(skip) == 10
    return skip


def index(k):
    items = json.loads((ROOT / "index" / f"files{k:02d}.json").read_text())
    z = [r for r in items if r["name"].endswith(".wav")]
    assert all(r["sr"] == SR and r["channels"] >= 6 and r["data"] == "data" for r in z)
    assert len(z) == len({r["name"] for r in z})
    return {r["name"]: r for r in z}


def annotations(k):
    with (ROOT / f"table{k:02d}.csv").open() as f:
        return sorted(
            (r["filename"], int(r["channelindex"]), float(r["onset"]), float(r["offset"]))
            for r in csv.DictReader(f)
        )


def choose(entries, info, skip, k, ch):
    source = {}
    for name, h, a, b in entries:
        assert h in (0, 1) and 0 <= a < b
        if h == ch and stem(name) not in skip:
            source.setdefault(name, []).append((a, b))
    candidates = []
    for name, events in source.items():
        meta = info[name]
        frames = (meta["size"] - 44) // (2 * meta["channels"])
        for first, _ in events:
            t = max(0.0, math.floor((first - 0.25) * 1000) / 1000)
            if round(t * SR) + 10 * SR > frames:
                continue
            marks = [(a, b) for a, b in events if t + 0.249 <= a < b <= t + 9.751]
            candidates.append((-len(marks), name, t, marks))
    negative, name, t, marks = min(candidates)
    assert negative < 0
    r = info[name]
    size = r["channels"] * 2
    return {
        "pair": k,
        "sensor": ch,
        "name": name,
        "time": t,
        "count": -negative,
        "nchan": r["channels"],
        "first": r["location"] + 44 + size * round(t * SR),
        "bytes": size * SR * 10,
        "events": [[round(a * SR) - round(t * SR), round(b * SR) - round(t * SR)] for a, b in marks],
    }


def selections():
    skip = exclusions()
    z = []
    for k in range(1, 11):
        meta = index(k)
        rows = annotations(k)
        assert all(r[0] in meta for r in rows)
        z.extend(choose(rows, meta, skip, k, h) for h in range(2))
    return z


def name(r):
    return f"pair{r['pair']:02d}-channel{r['sensor']}.pcm"


def samples(row):
    v = np.fromfile(OUT / name(row), dtype="<i2")
    assert v.nbytes == row["bytes"]
    return v.reshape(-1, row["nchan"]).astype(float) / 32768


if __name__ == "__main__":
    rows = selections()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "windows.json").write_text(json.dumps(rows, indent=1) + "\n")
    for r in rows:
        print(r["pair"], r["sensor"], r["nchan"], r["count"], r["time"])
