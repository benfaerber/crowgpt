"""Local player with real sound, resynthesized clicks, and equal-species intervals."""

import base64
import hashlib
import io
import json
import pickle
import sqlite3
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0160-rhythm-across-pauses"))
import functools
import operator

from sequences import consecutive, load, scan

DATA = scan.DATA / "experiments"
OUT = DATA / HERE.name / "report"


def wav(y):
    buf = io.BytesIO()
    sf.write(buf, y, 16000, format="WAV", subtype="PCM_16")
    return base64.b64encode(buf.getvalue()).decode()


def recording(f, db):
    key = f["rid"]
    fresh = isinstance(key, tuple)
    rid = key[0] if fresh else key
    ref, by, lic, path = db.execute(
        "select source_ref,recordist,license,file_path from recordings where id=?",
        (rid,),
    ).fetchone()
    assert str(ref).isdigit() and lic.startswith(
        ("http://creativecommons.org/", "https://creativecommons.org/")
    )
    if fresh:
        p = Path(path)
        if not p.exists():
            p = scan.DATA / path.split("/data/")[-1]
        raw = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-threads",
                "1",
                "-ss",
                str(key[1]),
                "-i",
                str(p),
                "-t",
                "300",
                "-ac",
                "1",
                "-ar",
                "16000",
                "-f",
                "f32le",
                "-",
            ]
        )
        assert hashlib.sha256(raw).hexdigest() == f["sha"]
        y = np.frombuffer(raw, dtype="<f4")
    else:
        rec = pickle.loads((scan.OUT / f"{rid}.pkl").read_bytes())
        y = scan.sound(rec["path"])
        assert hashlib.sha256(y.tobytes()).hexdigest() == rec["sha"]
    return y, {
        "ref": ref,
        "by": by,
        "lic": lic,
        "name": f["species"].replace("-", " ").title(),
        "new": fresh,
    }


def clicks(onsets):
    wave = np.zeros(16 * (onsets[-1] + 460))
    t = np.arange(1920) / 16000
    note = 0.62 * np.sin(2 * np.pi * 880 * t) * np.exp(-40 * t) * np.minimum(1, t * 250)
    for u in onsets:
        wave[u * 16 : u * 16 + len(t)] = note
    return wav(wave)


def example(f, trains, db):
    y, meta = recording(f, db)
    a = trains[0]["a"][0] - 24
    b = trains[-1]["b"][-1] + 28
    y = y[a * 160 : b * 160].copy()
    y *= 0.89 / max(abs(y))
    y[:120] *= np.linspace(0, 1, 120)
    y[-120:] *= np.linspace(1, 0, 120)
    wave = np.max(abs(y[: len(y) // 720 * 720].reshape(720, -1)), axis=1)
    onsets = [((t["a"] - a) * 10).tolist() for t in trains]
    core = (
        onsets[0][1:-1]
        if len(trains) == 1
        else functools.reduce(operator.iadd, onsets, [])
    )
    forward = [v - core[0] + 240 for v in core]
    backward = [core[-1] - v + 240 for v in core[::-1]]
    return meta | {
        "forward": clicks(forward),
        "reverse": clicks(backward),
        "onsets": onsets,
        "ms": int(b - a) * 10,
        "wave": np.rint(48 * np.sqrt(wave)).astype(int).tolist(),
        "src": wav(y),
    }


def candidates(data, db):
    index = {
        i
        for i, raw, lic in db.execute(
            "select id,raw,license from recordings where downloaded=1"
        )
        if '"rmk"' in raw and lic and "creativecommons.org" in lic
    }
    for f in data:
        key = f["rid"]
        if (key[0] if isinstance(key, tuple) else key) not in index:
            continue
        for k, t in enumerate(f["series"]):
            if not 4 <= t["n"] <= 10 or t["quality"] < 0.5:
                continue
            yield f, k, t


def main():
    db = sqlite3.connect(f"file:{scan.DATA}/corvid.db?mode=ro", uri=True)
    data = [f for f in load() if f["group"] == "test"] + [
        f
        for f in pickle.loads((DATA / "0170-fresh-recordings/blocks.pkl").read_bytes())
        if f["group"] == "new"
    ]
    examples = list(candidates(data, db))
    clips = []
    chosen = set()
    for name in [
        "american-crow",
        "common-raven",
        "torresian-crow",
        "carrion-crow",
        "hooded-crow",
        "house-crow",
        "fish-crow",
        "large-billed-crow",
        "american-crow",
    ]:
        pool = []
        for f, k, t in examples:
            if f["species"] != name or t["n"] < 6 or f["rid"] in chosen:
                continue
            d = np.diff(t["a"])[1:-1] * 10
            diff = d[-1] - d[0]
            counter = name == "american-crow" and len(clips) > 0
            if (diff < 0) != counter or not 30 <= abs(diff) <= 280 or min(d) < 250:
                continue
            score = (
                2 * t["clean"]
                + t["similar"]
                + t["regular"]
                + t["quality"]
                - abs(abs(diff) - 110) / 200
                - np.std(d) / 250
            )
            pool.append((score, f, t))
        if pool:
            _, f, t = max(pool, key=lambda r: r[0])
            clips.append(example(f, [t], db))
            chosen.add(f["rid"])
    pairs = []
    for name in ["american-crow", "common-raven"]:
        opts = []
        for f, k, x in examples:
            if f["species"] != name or k + 1 == len(f["series"]):
                continue
            y = f["series"][k + 1]
            if not consecutive(x, y) or not 4 <= y["n"] <= 8:
                continue
            gap = y["a"][0] - x["b"][-1]
            if gap > 450:
                continue
            a, b = [np.diff(t["a"]) for t in (x, y)]
            if not (a[-1] > a[0] + 6 and a[-1] > b[0] + 6 and b[-1] > b[0] + 5):
                continue
            score = (
                sum(int(t["similar"]) + t["regular"] + t["quality"] for t in [x, y])
                - abs(a[0] - b[0]) / 10
                - gap / 1000
            )
            opts.append((score, f, x, y))
        _, f, x, y = max(opts, key=lambda r: r[0])
        pairs.append(example(f, [x, y], db))
    db.close()
    for c in clips + pairs:
        print(c["name"], c["ref"], c["onsets"])
    results = json.loads((HERE / "results.json").read_text())
    table = results["pooled_full"]["species"]
    payload = json.dumps({"clips": clips, "pairs": pairs, "table": table}).replace(
        "<", "\\u003c"
    )
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "index.html").write_text(
        (HERE / "report.html").read_text().replace("/*payload*/{}", payload)
    )


if __name__ == "__main__":
    main()
