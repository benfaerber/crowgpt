"""Join visual annotations and remove repeated views of one interaction."""

import csv
import hashlib
import json
import sys
from collections import Counter

import numpy as np
from landmarks import HERE, HZ, OUT, digest, events, marks, second

sys.path.insert(0, str(HERE.parent / "0236-marked-american-crows"))

# isort: split
from marked import by, save

KEY = "da574fca60d876761c0a8e23cc1d94287ff56197e253cddf714343583256b325"
VERSION = "e33efe6c1514f7774427c1c4a21adbb5b6619c9936d644a3316fcde6d1ff2269"


def read():
    rows = events()
    assert digest(rows) == KEY
    assert rows == json.loads((OUT / "events.json").read_text())
    p = HERE / "intervals.tsv"
    assert hashlib.sha256(p.read_bytes()).hexdigest() == VERSION
    result = []
    for e, v in zip(
        rows, csv.DictReader(p.read_text().splitlines(), delimiter="\t"), strict=True
    ):
        assert e["seq"] == int(v["seq"])
        for i, mark in enumerate(v["marks"].split(",")):
            assert mark[0] in "ITON"
            onset = end = None
            if mark != "N":
                a, b = map(int, mark[1:].split("-"))
                assert 1 <= a <= b <= e["n"]
                onset = e["a"] + (a - 1) / HZ
                end = e["a"] + b / HZ
            result.append(
                e
                | {
                    "grade": mark[0],
                    "on": onset,
                    "off": end,
                    "item": bool(int(v["item"])),
                    "primary": i == 0,
                }
            )
    return result


def merge(v):
    out = []
    for grade in "ITO":
        temp = []
        for r in sorted([r for r in v if r["grade"] == grade], key=lambda r: r["on"]):
            if temp and temp[-1]["off"] + 0.0625 >= r["on"]:
                row = temp[-1]
                row["off"] = max(row["off"], r["off"])
                row["seqs"].append(r["seq"])
                row["item"] |= r["item"]
            else:
                temp.append(
                    {
                        "on": r["on"],
                        "off": r["off"],
                        "grade": grade,
                        "seqs": [r["seq"]],
                        "item": r["item"],
                    }
                )
        out.extend(temp)
    return sorted(out, key=lambda z: z["on"])


def annotated(k):
    g = [v for v in read() if v["deck"] == k]
    clips = {}
    for r in marks() if k == 1 else second():
        if r["kind"] != "D" or not r["contacts"]:
            continue
        h = [v for v in g if v["no"] == r["no"]]
        clips[r["no"]] = r | {
            "touch": merge(h),
            "has_slow": any(44 <= q["seq"] <= 46 for q in h),
        }
    assert set(clips) == set(by(g, "no"))
    return list(clips.values())


def tally(k):
    rows = [v for v in read() if v["deck"] == k]
    originals = [r for r in rows if r["primary"]]
    clips = annotated(k)
    refined = [z for r in clips for z in r["touch"]]
    out = {
        "N": len(originals),
        "frames": sum(r["n"] for r in originals),
        "initial": dict(Counter(r["grade"] for r in originals)),
        "extra": len(rows) - len(originals),
        "merged": dict(Counter(r["grade"] for r in refined)),
        "clips": len(clips),
        "uploaders": len(by(clips, "uploader")),
    }
    for grade in ["I", "IT"]:
        h = [r for r in clips if any(z["grade"] in grade for z in r["touch"])]
        v = [z for z in refined if z["grade"] in grade]
        u = [r for r in originals if r["grade"] in grade]
        delta = [r["t"] - r["on"] for r in u]
        out[grade] = {
            "n": len(v),
            "item": sum(z["item"] for z in v),
            "clips": len(h),
            "uploaders": len(by(h, "uploader")),
            "duration_quartiles": np.percentile(
                [z["off"] - z["on"] for z in v], [25, 50, 75]
            ),
            "original_minus_start": np.percentile(delta, [10, 25, 50, 75, 90]),
            "inside": sum(r["on"] <= r["t"] <= r["off"] for r in u),
            "possible": len(u),
        }
    return out


if __name__ == "__main__":
    g = {"key": KEY, "sha256": VERSION, "first": tally(1), "second": tally(2)}
    save(HERE / "visual.json", g)
    print((HERE / "visual.json").read_text())
