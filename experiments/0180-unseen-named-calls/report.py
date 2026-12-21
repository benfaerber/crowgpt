"""Build a self-contained, read-only audio report from the exchange tests."""

import base64
import io
import json
import runpy
import sqlite3
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0187-quiet-partner"))
from detect import ROWS, F, dataset, extract, score
from identity import pair
from validation import rule, series


def track(db, r, item, decision):
    ref, author, license = db.execute(
        "select source_ref,recordist,license from recordings where id=?", (r["rid"],)
    ).fetchone()
    assert str(ref).isdigit() and license.startswith("https://creativecommons.org/")
    y = F.load(ROWS[r["rid"]])
    buf = io.BytesIO()
    sf.write(buf, y, 16000, format="WAV", subtype="PCM_16")
    a = abs(y)
    bins = np.maximum.reduceat(
        a, np.linspace(0, len(y), 900, endpoint=False, dtype=int)
    )
    return {
        "name": r["name"],
        "female": r["female"],
        "date": r["date"],
        "ref": str(ref),
        "author": author,
        "license": license,
        "wave": np.round(100 * np.sqrt(bins / max(bins))).astype(int).tolist(),
        "starts": item["gatestarts"],
        "marks": [r["a"][0], r["b"]] if "b" in r else [],
        "ms": len(y) / 16,
        "s": decision.tolist() if decision is not None else [],
        "wav": base64.b64encode(buf.getvalue()).decode(),
    }


def main():
    first, extra, feat = series()
    test = pair(extra)
    days = {r["date"] for r in test}
    train = [r for r in pair(first) if r["date"] not in days]
    solo = rule(train, test, feat, "spectrum")
    truth = np.array([r["sex"] == "female" for r in test])
    assert ((solo > 0) == truth).sum() == 95 and len(test) == 116
    labels, clear, train, _, _, feat = dataset()
    data = extract(labels, clear, [], train, feat)
    pred = score(train, data, "gate", feat)
    db = sqlite3.connect(f"file:{F.DATA}/corvid.db?mode=ro", uri=True)
    tracks = [
        track(db, r, q, pred.get(r["name"])) for r, q in zip(labels, data, strict=True)
    ]
    db.close()
    baseline = runpy.run_path(str(HERE.parent / "0195-same-exchanges/run.py"))[
        "baseline"
    ]
    previous = baseline(labels, train)
    fixed = 0
    for r in tracks:
        p = previous.get(r["name"])
        r["earlier"] = None if p is None else bool(p[0] > p[1])
        if (
            p is not None
            and r["earlier"] != r["female"]
            and (r["s"][0] > r["s"][1]) == r["female"]
        ):
            fixed += 1
    assert len(previous) == 25 and fixed == 7
    assert len(tracks) == 28 and len(pred) == 27
    assert sum((r["s"][0] > r["s"][1]) == r["female"] for r in tracks if r["s"]) == 24
    assert (
        sum(
            (r["s"][0] > 0) == r["female"] and (r["s"][1] > 0) != r["female"]
            for r in tracks
            if r["s"]
        )
        == 16
    )
    out = F.DATA / "experiments" / HERE.name / "report"
    out.mkdir(exist_ok=True, parents=True)
    payload = json.dumps(tracks, separators=(",", ":")).replace("<", r"\u003c")
    html = (HERE / "report.html").read_text().replace("__TRACKS__", payload)
    (out / "index.html").write_text(html)
    print(out, len(html))


if __name__ == "__main__":
    main()
