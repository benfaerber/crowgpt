"""One fixed acoustic excerpt per attributed recording, with cross-checks against the catalog."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0442-hearing-a-nest-again"),
    str(HERE.parent / "0236-marked-american-crows"),
    str(HERE.parent / "0237-begging-within-bird"),
]
import match_nests as mn  # isort: skip
import marked as mk  # isort: skip
import patches as pt  # isort: skip
import numpy as np

wa = mn.wa
ex = wa.ex
sa = wa.sa
Run = wa.Run
OUT = wa.nm.DATA / "experiments" / HERE.name

import hashlib
import json
import sqlite3
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

CACHE = OUT / "clips.npz"
RATE = pt.SR
PATCH = pt.LENGTH
BLOCKS = {
    "voice": ("ear", "spectrum"),
    "ear": ("ear",),
    "spectrum": ("spectrum",),
    "first": ("start_ear", "start_spectrum"),
    "quiet": ("low_ear", "low_spectrum"),
    "level": ("level",),
    "duration": ("length",),
    "timing": ("gaps",),
}


def catalog():
    rows = mk.rows()
    assert len(rows) == len({r["sha"] for r in rows}) == 471
    assert all(not r["exclude"] and r["annotations"] == 1 for r in rows)
    attrs = defaultdict(set)
    db = sqlite3.connect(f"file:{wa.nm.DATA}/corvid.db?mode=ro", uri=True, timeout=5)
    try:
        for r in rows:
            attrs[r["bird"]].add((r["territory"], r["sex"], r["age"]))
            raw, date, location = db.execute(
                "select raw,date,location from recordings where id=?", (r["id"],)
            ).fetchone()
            assert r["site"] == hashlib.sha256(str(location).encode()).hexdigest()[:12]
            assert (r["bird"][-2:] == date[2:4]) == (r["age"] == "juvenile")
            assert r["territory"] == r["bird"][2:6]
            z = json.loads(raw)
            assert (
                date == r["date"]
                and z["life_stage_display"] == r["age"]
                and z["specimen_sex_display"] == r["sex"]
            )
            (v,) = z["vocalizations"]
            assert (
                mk.code(v.get("Comments") or "", r["age"]) == r["bird"]
                and v["Vocalization"] == r["label"]
            )
            r["master"] = z["page"]["Master Recording Index"]
            assert r["master"] and r["site"] and r["territory"]
    finally:
        db.close()
    assert len(attrs) == 41 and all(len(v) == 1 for v in attrs.values())
    assert len({r["territory"] for r in rows}) == 10 and len({r["date"] for r in rows}) == 23
    return rows


def logpowers(v):
    z = np.log(v)
    return np.array([z, z**2, z**3])


def fixed(x, mid):
    if len(x) < PATCH:
        raise ValueError("clip too short")
    start = int(np.clip(mid - PATCH // 2, 0, len(x) - PATCH))
    return x[start : start + PATCH]


def digest(x):
    return hashlib.sha256(x.tobytes()).hexdigest()


def gaps(spans):
    """Visible count, median detected duration, median and first start-to-start interval."""
    begins = np.array([s for s, e in spans])
    width = np.array([e - s for s, e in spans])
    return np.array(
        [
            len(spans),
            np.median(width) if len(width) else 0,
            np.median(np.diff(begins)) if len(spans) > 1 else 0,
            begins[1] - begins[0] if len(spans) > 1 else 0,
        ]
    )


def cut(r):
    m = mk.read(r, 16000)
    assert digest(m) == r["sha"]
    _, spans = mk.detect(mk.power(m))
    assert [list(t) for t in spans] == r["spans"]
    x = mk.read(r, RATE)
    loud, low, z, contrast = pt.positions(x)
    a = x[loud * pt.HOP : loud * pt.HOP + PATCH]
    b = x[low * pt.HOP : low * pt.HOP + PATCH]
    # 10 ms frame grid with the offset used in 0251.
    center = round(RATE * (0.015 + 0.005 * sum(spans[0]))) if spans else loud * pt.HOP + PATCH // 2
    c = fixed(x, center)
    assert len(a) == len(b) == len(c) == PATCH
    out = {
        k: r[k]
        for k in (
            "date",
            "age",
            "sex",
            "territory",
            "site",
            "master",
            "quality",
            "label",
            "series",
            "bird",
            "id",
        )
    }
    out.update(
        name=r["bird"],
        original=r["sha"],
        sha=digest(a),
        low_sha=digest(b),
        start_sha=digest(c),
        separated=abs(loud - low) >= 9,
        level=np.array([z, contrast]),
        length=logpowers(r["duration"]),
        file_duration=r["duration"],
        gaps=gaps(spans),
        detected=len(spans),
        loud=loud,
        low=low,
        matched=len(spans) == r["count"] and not r["series"],
    )
    for key, y in [("", a), ("low_", b), ("start_", c)]:
        out[key + "ear"] = sa.EAR.embed(y)
        out[key + "spectrum"] = ex.spectral(y)
    return out


def read():
    d = sa.read_part(CACHE)
    assert len(set(d["sha"])) == len(d["name"]) == 471
    assert np.all(d["name"] == d["bird"])
    return d


def audit(d):
    summary = {}
    for stage, kind in [("juvenile", "beg"), ("adult", "call")]:
        use = (d["age"] == stage) & (d["label"] == kind)
        groups = Counter(zip(d["name"][use], d["date"][use], strict=True))
        dates_by_index = defaultdict(set)
        for i, t in zip(d["master"][use], d["date"][use], strict=True):
            dates_by_index[i].add(t)
        summary[stage] = {
            "files": int(use.sum()),
            "bird_dates": len(groups),
            "independent_quiet": int(d["separated"][use].sum()),
            "matched": int(d["matched"][use].sum()),
            "duration_range": [
                float(d["file_duration"][use].min()),
                float(d["file_duration"][use].max()),
            ],
            "index_repeats_across_days": sum(len(v) > 1 for v in dates_by_index.values()),
            "distinct": {
                k: len(set(d[k][use]))
                for k in ("name", "territory", "date", "site", "sha", "low_sha", "start_sha", "master")
            },
            "quality": dict(Counter(d["quality"][use])),
        }
    return summary


def prepare():
    job = Run("0444 American crow clips", ["select", "audio", "verify"])
    with job.stage("select"):
        assert RATE == ex.SR and PATCH == 21600
        rows = catalog()
    with job.stage("audio") as st, ProcessPoolExecutor(4, initializer=sa.init) as pool:
        clips = []
        for i, x in enumerate(pool.map(cut, rows, chunksize=5), 1):
            clips.append(x)
            if i % 10 == 0 or i == len(rows):
                st.update(i, len(rows))
    with job.stage("verify"):
        d = sa.pack(clips)
        assert len(set(d["sha"])) == len(rows)
        assert d["original"].tolist() == [r["sha"] for r in rows]
        sa.write(CACHE, d)
        summary = audit(read())
        (HERE / "audit.json").write_text(json.dumps(summary, indent=1, allow_nan=False) + "\n")
        print(summary)


if __name__ == "__main__":
    prepare()
