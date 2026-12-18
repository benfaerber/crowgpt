import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0518-heard-across-the-room"))
import room_match as rm  # isort: skip
import numpy as np

Run = rm.Run

sys.path.insert(0, str(HERE.parent / "0519-other-recordings"))
import pick_windows as pw  # isort: skip
import csv

SR = pw.SR
OUT = pw.OUT.parent / HERE.name


def marks():
    raw = pw.ROOT
    with (raw / "two.csv").open() as f:
        double = sorted(
            {
                (r["filename"], int(r["channelindex"]), float(r["onset"]), float(r["offset"]))
                for r in csv.DictReader(f)
            }
        )
    assert all(m[1] == 2 for m in double)
    clean = sorted(set(pw.annotations(8)))
    skip = pw.exclusions()
    singles = pw.index(8)
    others = json.loads((raw / "double_index" / "files08.json").read_text())
    doubles = {r["name"]: r for r in others if r["name"].endswith(".wav")}
    assert len(doubles) == sum(r["name"].endswith(".wav") for r in others)

    def window(m):
        name, h, a, b = m
        r = (doubles if h == 2 else singles)[name]
        assert r["channels"] == 9 and r["sr"] == SR and r["data"] == "data"
        assert a < b
        start = round(a * SR)
        length = round(b * SR) - start
        pad = round(SR * 0.1)
        chunk = (length + 2 * pad) * 18
        first = 44 + (start - pad) * 18
        if first < 44 or first + chunk > r["size"] or pw.stem(name) in skip:
            return None
        return {
            "name": name,
            "start": start,
            "length": length,
            "pad": pad,
            "h": h,
            "bytes": chunk,
            "first": first + r["location"],
        }

    def clash(m):
        name, _, a, b = m
        return any(n == name and a < y and b > x for n, h, x, y in double)

    targets = [v for m in double if (v := window(m)) is not None]
    candidates = [v for m in clean if not clash(m) and (v := window(m)) is not None]
    result = []
    for target in targets:
        src = closest(target, candidates)
        candidates.remove(src)
        result.extend((target, src))
    for i, v in enumerate(result):
        v["pcm"] = f"mark{i:04d}.pcm"
    return result


def closest(t, items):
    def key(r):
        delta = r["length"] / t["length"]
        return (
            r["name"] != t["name"],
            not (0.8 <= delta <= 1.2),
            abs(np.log(delta)),
            r["name"],
            r["start"],
        )

    return min(items, key=key)


def samples(row):
    x = np.fromfile(OUT / row["pcm"], dtype="<i2")
    assert x.nbytes == row["bytes"]
    return x.reshape(-1, 9)[:, :6].astype(float) / 32768


if __name__ == "__main__":
    v = marks()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "windows.json").write_text(json.dumps(v, indent=1) + "\n")
    ratios = [a["length"] / b["length"] for a, b in zip(v[1::2], v[::2], strict=True)]
    print(len(v), sum(r["bytes"] for r in v), np.quantile(ratios, [0, 0.1, 0.5, 0.9, 1]))
