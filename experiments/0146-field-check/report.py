"""Build the private evidence browser from the local experiment caches."""

import json
import pickle
import sqlite3
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr
from scipy.signal import butter, sosfilt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0142-begging-or-foraging"))
from audit import matches

sys.path.insert(0, str(HERE.parent / "0138-caw-endings"))
import endings as EX
from scan import DATA
from scan import OUT as INDEX

DB = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
OUT = DATA / "experiments" / HERE.name / "report"
OUT.mkdir(exist_ok=True, parents=True)


def cache(prefix, name):
    path = next((DATA / "experiments").glob(f"{prefix}*/{name}"))
    with path.open("rb") as f:
        return pickle.load(f)


def info(i):
    row = DB.execute(
        "SELECT source_ref,recordist,license,file_path,raw FROM recordings WHERE id=?",
        (i,),
    ).fetchone()
    assert '"rmk"' in row[-1]
    return row[:4]


def sample(i, name, center=None, span=None):
    ref, author, license, path = info(i)
    if not Path(path).exists():
        path = DATA / path.split("/data/")[-1]
    y, sr = sf.read(path, dtype="float32", always_2d=True)
    y = soxr.resample(y.mean(1), sr, 16000)
    if span is not None:
        start, end = span
    else:
        if center is None:
            b = sosfilt(butter(4, [500, 4500], btype="band", fs=16000, output="sos"), y)
            e = np.mean(b[: len(b) // 800 * 800].reshape(-1, 800) ** 2, 1)
            center = (np.argmax(np.convolve(e, np.ones(9), "valid")) + 4.5) / 20
        start = max(0, min(center - 3, len(y) / 16000 - 6))
        end = start + 6
    start = max(0, start)
    y = y[int(start * 16000) : int(end * 16000)].copy()
    y *= 0.82 / max(np.abs(y).max(), 1e-7)
    y[:160] *= np.linspace(0, 1, 160)
    y[-160:] *= np.linspace(1, 0, 160)
    sf.write(OUT / (name + ".wav"), y, 16000, subtype="PCM_16")
    w = np.max(abs(y[: len(y) // 300 * 300]).reshape(300, -1), axis=1)
    return {
        "wave": np.round(100 * np.sqrt(w)).astype(int).tolist(),
        "file": name + ".wav",
        "xc": ref,
        "by": author,
        "license": license.replace("https://creativecommons.org/licenses/", "").strip(
            "/"
        ),
        "seconds": round(len(y) / 16000, 3),
        "start": round(start, 2),
    }


def behavior():
    rows = cache("0142", "scored.pkl")
    pairs = matches(rows, "beg")
    out = []
    for i, (a, b) in enumerate(sorted(pairs, key=lambda p: p[0][0]["date"])):
        item = {
            "date": a[0]["date"],
            "named": all(any(x["qt"] for x in q) for q in [a, b]),
        }
        for key, q in [("beg", a), ("forage", b)]:
            mean = float(np.mean([r["raw"] for r in q]))
            r = min(q, key=lambda x: abs(x["raw"] - mean))
            item[key] = dict(
                **sample(r["id"], f"{key}{i}"), score=round(mean, 3), n=len(q)
            )
        out.append(item)
    return out


def timing():
    candidates = []
    ids = {
        i
        for (i,) in DB.execute("""SELECT id FROM recordings WHERE slug='american-crow'
          AND raw like '%"rmk"%' AND downloaded=1""")
    }
    for i in sorted(ids):
        f = INDEX / f"{i}.pkl"
        if not f.exists():
            continue
        r = pickle.load(f.open("rb"))
        if not r["half"]:
            continue
        for t in EX.trains(r, minimum=4):
            if len(t.x) <= 7 and t.quality > 0.8 and t.similar and t.regular:
                candidates.append(t)
    used = set()
    out = []
    for sign in (1, -1, 1, -1):
        avail = [
            t
            for t in candidates
            if t.rid not in used and np.diff(t.x[:, 0], n=2)[-1] * sign > 0
        ]
        if not avail:
            continue
        t = max(avail, key=lambda t: min(t.x[:, 4]))
        used.add(t.rid)
        out.append(marked(t.rid, t.x[:, :2], f"pace{len(out)}"))
    return out


def marked(i, spans, name):
    start = max(0, float(spans[0][0] / 100 - 0.35))
    clip = sample(i, name, span=(start, float(spans[-1][1] / 100 + 0.5)))
    clip["ticks"] = [round(float(x / 100 - start), 3) for x, y in spans]
    return clip


def counts():
    rows = cache("0139", "features.pkl")
    out = []
    for n, k in enumerate(["attention", "contact", "appropriation", "reporting"], 2):
        q = [
            r
            for r in rows
            if r["kind"] == k and r["bird"] == "Necklace" and len(r["spans"]) == n
        ]
        r = sorted(q, key=lambda r: r["duration"])[len(q) // 2]
        out.append(
            dict(
                **marked(r["id"], np.array(r["spans"]), f"count{n}"),
                kind=k,
                bird=r["bird"],
            )
        )
    return out


def main():
    examples = {"pairs": behavior(), "timing": timing(), "counts": counts()}
    assert len(examples["pairs"]) == 8 and len(examples["timing"]) >= 2
    print({k: len(v) for k, v in examples.items()})
    page = (HERE / "report.html").read_text()
    (OUT / "index.html").write_text(
        page.replace(
            "/*DATA*/null",
            json.dumps(examples, ensure_ascii=False).replace("<", "\\u003c"),
        )
    )


if __name__ == "__main__":
    main()
