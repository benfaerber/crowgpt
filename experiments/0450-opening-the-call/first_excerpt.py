"""Three equal windows from a measured call plus background and fixed-channel checks."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0445-follow-the-voice")]
import follow as fl  # isort: skip
import numpy as np

rd = fl.rd
Run = rd.Run
ma = rd.ma
wa = ma.wa
sa = wa.sa
ex = ma.ex
OUT = wa.nm.DATA / "experiments" / HERE.name


import argparse
import json
from concurrent.futures import ProcessPoolExecutor

import soundfile as sf

WIDTH = 3600
RATE = 48000
assert RATE == ex.SR == ma.RATE
CROW = "crow"


def frame(i):
    return 720 + 480 * i


def preflight():
    rows = ma.catalog()
    source = ma.read()
    assert [r["sha"] for r in rows] == source["original"].tolist()
    return [
        (i, r)
        for i, r in enumerate(rows)
        if (r["age"], r["label"]) in {("juvenile", "beg"), ("adult", "call")} and r["spans"]
    ]


def fixed(y):
    if len(y) < WIDTH:
        raise ValueError("shorter than the fixed excerpt")
    middle = (len(y) - WIDTH) // 2
    return y[:WIDTH], y[middle : middle + WIDTH], y[-WIDTH:]


def add(out, name, x):
    assert len(x) == WIDTH or name == "entire"
    out[name + "_sha"] = ma.digest(np.ascontiguousarray(x))
    out[name + "_ear"] = sa.EAR.embed(x)
    out[name + "_spectrum"] = ex.spectral(x)


def control(out, name, x):
    out[name + "_valid"] = x is not None
    if x is None:
        out[name + "_sha"] = ""
        for key in ("ear", "spectrum"):
            out[name + "_" + key] = np.zeros_like(out["first_" + key])
    else:
        add(out, name, x)


def measure(y, index, duration):
    out = {
        "index": index,
        "micros": duration,
        "samples": len(y),
        "whole_sha": ma.digest(y),
        "power": float(ex.levels(y[:, None])[0]),
    }
    for name, x in zip(("first", "middle", "last"), fixed(y), strict=True):
        add(out, name, x)
    return out


def intersects(marks, a, b):
    return any(left < b and right > a for left, right in marks)


def cut(t):
    i, r = t
    raw = ma.mk.read(r, 16000)
    assert ma.digest(raw) == r["sha"]
    _, spans = ma.mk.detect(ma.mk.power(raw))
    assert [list(z) for z in spans] == r["spans"]
    marks = [(frame(s), frame(e)) for s, e in spans]
    x = ma.mk.read(r, RATE)
    a, b = marks[0]
    assert 0 <= a < b <= len(x)
    out = measure(x[a:b], i, (spans[0][1] - spans[0][0]) * 10000)
    add(out, "entire", x[a:b])
    u = a - 8400
    control(out, "pre", x[u : u + WIDTH] if u >= 0 and not intersects(marks, u, u + WIDTH) else None)
    _, low, _, _ = ma.pt.positions(x)
    base = low * ma.pt.HOP
    u = base + (ma.PATCH - WIDTH) // 2
    control(out, "quiet", x[u : u + WIDTH] if not intersects(marks, u, u + WIDTH) else None)
    out["check"] = ma.digest(x[base : base + ma.PATCH])
    out["begin"] = a
    return out


def wild(job):
    stem, rows, marks = job
    result = []
    with sf.SoundFile(wa.nm.filename(stem)) as tape:
        for i, start, end, ch in rows:
            x = ex.clip(tape, start, end)
            assert ex.levels(x).argmax() == ch
            y = x[:, ch].copy()
            out = measure(y, i, end - start)
            for j in (0, 1):
                name = f"fixed{j}"
                if j == ch:
                    for key in ("ear", "spectrum", "sha"):
                        out[name + "_" + key] = out["first_" + key]
                else:
                    add(out, name, x[:WIDTH, j])
            a = start - 175000
            b = start - 100000
            ok = a >= 0 and not intersects(marks, a, b)
            control(out, "pre", ex.clip(tape, a, b)[:, ch].copy() if ok else None)
            result.append(out)
    return result


def jobs(site):
    d = wa.read(site)
    todo = []
    for seq in wa.tempo.read_wild()[site]:
        stem = Path(seq[0].file).stem
        idx = np.flatnonzero(d["stem"] == stem)
        marks = [(r.start, r.end) for r in seq]
        rows = []
        for i in idx:
            j = d["row"][i]
            assert d["name"][i] == seq[j].bird and marks[j] == (d["start"][i], d["end"][i])
            rows.append((int(i), *marks[j], int(d["channel"][i])))
        for k in range(0, len(rows), 24):
            todo.append((stem, rows[k : k + 24], marks))
    assert len(d["name"]) == sum(len(q) for _, q, _ in todo)
    return todo


def link(site, extra):
    ix = extra["index"]
    assert np.all(np.diff(ix) > 0) and extra["samples"].min() >= WIDTH
    if site == CROW:
        d = fl.subset(ma.read(), ix)
        assert np.array_equal(d["low_sha"], extra["check"])
        assert np.array_equal(extra["whole_sha"], extra["entire_sha"])
    else:
        d = wa.read(site)
        assert np.array_equal(ix, np.arange(len(d["name"])))
        assert np.array_equal(d["sha"], extra["whole_sha"])
        assert np.array_equal(
            extra["first_sha"], np.where(d["channel"] == 0, extra["fixed0_sha"], extra["fixed1_sha"])
        )
        assert np.allclose(extra["power"], d["level"][ix, d["channel"]])
        assert np.sum(~extra["pre_valid"]) == {"A": 15, "B": 3}[site]
    assert not (set(extra) & set(d))
    d.update(extra)
    for name in ("first", "middle", "last", "whole"):
        assert len(set(d[name + "_sha"])) == len(ix)
    return d


def read(site):
    return link(site, sa.read_part(OUT / (site + ".npz")))


def prepare(site):
    run = Run("0450 Short excerpts " + site, ["selection", "excerpts", "verification"])
    with run.stage("selection"):
        items = preflight() if site == CROW else jobs(site)
    with run.stage("excerpts") as st, ProcessPoolExecutor(4, initializer=sa.init) as pool:
        rows = []
        for n, x in enumerate(pool.map(cut if site == CROW else wild, items), 1):
            rows.extend([x] if site == CROW else x)
            if n % 5 == 0 or n == len(items):
                st.update(n, len(items))
    with run.stage("verification"):
        z = sa.pack(rows)
        d = link(site, z)
        sa.write(OUT / (site + ".npz"), z)
        assert np.array_equal(read(site)["first_sha"], d["first_sha"])
        groups = {"all": np.ones(len(rows), bool)}
        if site == CROW:
            for stage in ("juvenile", "adult"):
                groups[stage] = d["age"] == stage
                groups[stage + "_matching"] = groups[stage] & d["matched"]
        out = {}
        for key, ix in groups.items():
            out[key] = {
                "clips": int(ix.sum()),
                "length_ms": [float(q / 1000) for q in [d["micros"][ix].min(), d["micros"][ix].max()]],
                "valid": {k: int(d[k][ix].sum()) for k in z if k.endswith("_valid")},
                "distinct": {k: len(set(z[k][ix]) - {""}) for k in z if k.endswith("_sha")},
            }
        print(site, out)
        (HERE / f"audio_{site.lower()}.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", choices=[CROW, "A", "B"])
    args = parser.parse_args()
    for site in [args.site] if args.site else ["A", "B", CROW]:
        prepare(site)
