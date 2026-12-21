"""Score a frozen anonymous visual read after restoring the natural direction."""

import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np
from sheets import OUT, cases, index, save

# isort: split
from reporting import selected, stats_set

HERE = Path(__file__).resolve().parent
DIGEST = "da097c033984c4d5ce00f7fdf0a92ba2282c36deb681ff04af3e3cc894a33708"


def graded():
    path = HERE / "marks.txt"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == DIGEST
    grades = "".join(path.read_text().split())
    key = json.loads((OUT / "key.json").read_text())
    assert cases() == key
    return [r | {"grade": c} for r, c in zip(key, grades, strict=True)]


def counts(seq):
    d = Counter(r["grade"] for r in seq)
    return dict(n=len(seq), **{k: d[k] for k in "RPXU"}, compatible=d["R"] + d["P"])


def main():
    g = graded()
    look = {r["id"]: r["grade"] for r in g if r["kind"] == "candidate"}
    rows = [r | {"grade": look[r["id"]]} for r in selected(index())]
    out = {
        "groups": {
            k: counts([r for r in g if r["kind"] == k])
            for k in ("candidate", "weak", "control")
        },
        "species": {
            sp: counts([r for r in rows if r["species"] == sp])
            for sp in sorted({r["species"] for r in rows})
        },
        "orientation": {
            str(d): counts([r for r in g if r["reverse"] == d]) for d in [False, True]
        },
    }
    print(out["groups"], out["orientation"])
    print({k: v for k, v in out["species"].items() if v["n"] >= 4})
    for subset, fn in [
        ("all", lambda r: True),
        ("american", lambda r: r["species"] == "american-crow"),
        ("other", lambda r: r["species"] != "american-crow"),
        ("new", lambda r: not r["seen_person"]),
        ("species_detected", lambda r: r["train"]["prob"] >= 0.3),
    ]:
        for klass in ("R", "RP", "X"):
            h = [r for r in rows if fn(r) and r["grade"] in klass]
            out[subset + "_" + klass] = q = stats_set(h, subset == "all")
            s = q.get("slowing", {})
            print(
                subset,
                klass,
                q["n"],
                q["contributors"],
                s.get("positive"),
                np.round(s.get("difference", []), 2),
                s.get("tail"),
            )
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
