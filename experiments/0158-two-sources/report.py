"""Build the local, labelled 0156–0158 playback report from the analysis rows."""

import base64
import io
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import run as mixtures
import soundfile as sf
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
NAMED = "0156-solo-and-exchange"
sys.path.insert(0, str(ROOT / "0157-visible-company"))
from common import DATA, scan
from display import ROWS, F
from sounds import OUT as VIDEO
from sounds import crop, selected, stamps


def audio(y, t, score, gain):
    y = y.copy() * gain
    assert np.max(abs(y)) <= 1
    y[:80] *= np.linspace(0, 1, 80)
    y[-80:] *= np.linspace(1, 0, 80)
    buf = io.BytesIO()
    sf.write(buf, y, 16000, format="WAV", subtype="PCM_16")
    n = 500
    wave = np.max(abs(y[: len(y) // n * n].reshape(n, -1)), axis=1)
    return {
        "score": score,
        "src": base64.b64encode(buf.getvalue()).decode(),
        "onsets": [int(a) for a in t],
        "ticks": len(y) / 160,
        "wave": np.rint(49 * np.sqrt(wave)).astype(int).tolist(),
    }


def credit(db, r):
    ref, by, license = db.execute(
        "select source_ref,recordist,license from recordings where id=?", (r["rid"],)
    ).fetchone()
    assert str(ref).isdigit() and license.startswith("https://creativecommons.org/")
    return {"ref": ref, "by": by, "license": license, "bird": r["bird"]}


def mixers(db):
    library = {r["rid"]: r for r in mixtures.prepare()}
    rows = json.loads((mixtures.OUT / "mixtures.json").read_text())
    rows.sort(key=lambda r: r["equal"] - r["base"])
    for percentile in [0.7, 0.1, 0.3, 0.5, 0.9]:
        r = rows[int(percentile * len(rows))]
        a, b = library[r["rid"]], library[r["partner"]]
        other = np.roll(b["clip"], r["lag"] * 160)
        clips = []
        for key, g in [("base", 0), ("faint", 0.25), ("middle", 0.5), ("equal", 1)]:
            signal = a["clip"] + g * other
            assert abs(mixtures.value(signal, a["t"]) - r[key]) < 1e-6
            clips.append(audio(signal[20000:88000], a["t"] - 125, r[key], 0.47))
        yield {"credits": [credit(db, q) for q in (a, b)], "clips": clips}


def natural(db):
    rows = json.loads((DATA / NAMED / "trains.json").read_text())
    for key in ["37", "61"]:
        group = sorted(
            [r for r in rows if r["cut"] == 12 and r["key"] == key],
            key=lambda r: r["t"][0],
        )
        a, b = group
        y = F.load(ROWS[a["rid"]])
        start = max(0, a["t"][0] - 28)
        y = y[start * 160 : (b["t"][-1] + 72) * 160]
        clip = audio(y, np.array(a["t"] + b["t"]) - start, None, 0.9 / max(abs(y)))
        yield {
            "key": key,
            "credit": credit(db, a),
            "names": [r["bird"] for r in group],
            "scores": [r["values"][0] for r in group],
            "clip": clip,
        }


def views():
    times = stamps()
    for i, pair in selected():
        if i not in [7, 31, 49, 66]:
            continue
        panel = Image.open(VIDEO / f"panel{(i - 1) // 8}.jpg")
        clips = []
        for j, r in enumerate(pair):
            x, y = 35 + 692 * j, 137 * ((i - 1) % 8)
            jpeg = io.BytesIO()
            panel.crop((x, y, x + 682, y + 132)).save(jpeg, format="JPEG", quality=92)
            signal, t = crop(r, times)
            clip = audio(signal, t + 2, r["values"][0], 0.89 / np.max(abs(signal)))
            clip.update(
                image=base64.b64encode(jpeg.getvalue()).decode(),
                many=bool(r["condition"]),
            )
            clips.append(clip)
        yield {"key": i, "clips": clips}


if __name__ == "__main__":
    db = sqlite3.connect(f"file:{scan.DATA}/corvid.db?mode=ro", uri=True)
    samples = {
        "mixes": list(mixers(db)),
        "named": list(natural(db)),
        "views": list(views()),
    }
    db.close()
    text = (
        (ROOT / NAMED / "report.html")
        .read_text()
        .replace("/*data*/{}", json.dumps(samples).replace("<", "\\u003c"))
    )
    report = DATA / NAMED / "report"
    report.mkdir(exist_ok=True, parents=True)
    (report / "index.html").write_text(text)
    print(report, len(text))
