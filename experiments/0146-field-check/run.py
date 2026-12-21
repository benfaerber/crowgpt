"""Read-only test on retained local captures. Keep all individual scores local."""

import json
import pickle
import sqlite3
import subprocess
import sys
from importlib import util
from pathlib import Path

import numpy as np
import soxr
from sklearn.metrics import roc_auc_score

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DB = ROOT / "fieldserver" / "instance" / "field.db"
OUT = ROOT / "data" / "experiments" / HERE.name
sys.path.insert(0, str(HERE.parent / "0143-predict-the-pause"))
from stream import OUT as FORECAST
from stream import Run, extract

sys.path.insert(0, str(HERE.parent / "0138-caw-endings"))
from endings import trains
from scan import events, power


def juvenile():
    spec = util.spec_from_file_location(
        "juvenile", next(HERE.parent.glob("0142*/begging.py"))
    )
    m = util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    m.init()
    return m, m.head()


def load():
    with sqlite3.connect(f"file:{DB}?mode=ro", uri=True) as db:
        rows = db.execute("""SELECT c.id,m.storage_ref FROM captures c JOIN media m
                ON m.capture_id=c.id WHERE c.keep=1 AND c.provenance='app'
                AND m.kind='audio' ORDER BY c.id,m.id""").fetchall()
        seen = set()
        for i, ref in rows:
            if i in seen:
                continue
            path = DB.parent / "media" / ref
            if not path.is_file():
                continue
            seen.add(i)
            spans = db.execute(
                "SELECT start_sec,end_sec FROM labels WHERE capture_id=? AND call_type='begging'",
                (i,),
            ).fetchall()
            yield i, path, spans


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    m, head = juvenile()
    models = pickle.load((FORECAST / "forecast.pkl").open("rb"))
    jobs = list(load())
    notes = []
    forecasts = []
    timing = []
    with Run("0146 local recordings", ["check"]).stage("check") as stage:
        for j, (i, path, spans) in enumerate(jobs, 1):
            data = subprocess.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-nostdin",
                    "-i",
                    str(path),
                    "-ac",
                    "1",
                    "-ar",
                    "48000",
                    "-f",
                    "f32le",
                    "-",
                ]
            )
            y = np.frombuffer(data, dtype="<f4")
            x, e = events(power(soxr.resample(y, 48000, 16000)))
            r = {
                "id": i,
                "who": str(i),
                "env": e,
                "x": x,
                "det": [(0, len(y) / 48000, 1.0)],
            }
            ts = list(trains(r, minimum=4))
            for t in ts:
                timing.append(float(np.diff(t.x[:, 0], n=2)[-1] * 10))
            cand = extract(r)
            if cand:
                u = np.array([q[3] for q in cand])
                predictions = [
                    models[k].predict_proba(u[:, : models[k].n_features_in_])[:, 1]
                    for k in ("base", "full")
                ]
                forecasts.extend(
                    zip([i] * len(cand), [q[-1][0] for q in cand], *predictions)
                )
            starts = np.arange(0, len(y) - m.SIZE // 2 + 1, m.SIZE)
            emb = np.stack(
                [
                    m.embed(np.pad(y[a : a + m.SIZE], (0, max(0, a + m.SIZE - len(y)))))
                    for a in starts
                ]
            )
            s = head.score("begging", emb)
            overlap = np.array(
                [
                    any(a / 48000 + 3 > lo and a / 48000 < hi for lo, hi in spans)
                    for a in starts
                ]
            )
            ranks = np.argsort(-s)
            notes.append(
                {
                    "id": i,
                    "beg": bool(spans),
                    "peak": float(max(s)),
                    "mean": float(s.mean()),
                    "peak_s": float(starts[ranks[0]] / 48000),
                    "windows": len(s),
                    "marked": int(sum(overlap)),
                    "first_hit": int(np.argmax(overlap[ranks]) + 1)
                    if overlap.any()
                    else None,
                    "trains": len(ts),
                    "pulses": len(cand),
                }
            )
            stage.update(j, len(jobs))
    notes.sort(key=lambda x: -x["peak"])
    (OUT / "review.json").write_text(json.dumps(notes, indent=2) + "\n")
    ids, y, p, q = np.array(forecasts).T
    z = np.array(timing)
    results = {
        "captures": len(notes),
        "marked": sum(r["beg"] for r in notes),
        "positive_ranks": [
            {
                "rank": i + 1,
                "windows": r["windows"],
                "overlap": r["marked"],
                "first_hit": r["first_hit"],
            }
            for i, r in enumerate(notes)
            if r["beg"]
        ],
        "mean_ranks": [
            i + 1
            for i, r in enumerate(sorted(notes, key=lambda r: -r["mean"]))
            if r["beg"]
        ],
        "sequences": len(timing),
        "slower": int(sum(z > 0)),
        "ties": int(sum(z == 0)),
        "calls": len(y),
        "files": len(set(ids)),
        "base_auc": roc_auc_score(y, p),
        "full_auc": roc_auc_score(y, q),
    }
    print(results)
    (HERE / "results.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
