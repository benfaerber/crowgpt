"""Local-only, read-only examples from the named-crow matched comparison."""

import json
import pickle
import sqlite3
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0139-named-crows"))
import features

OUT = features.DATA / "experiments" / HERE.name / "report"


def clip(r, source, con):
    ref, author, license = con.execute(
        "select source_ref,recordist,license from recordings where id=?", (r["id"],)
    ).fetchone()
    y = features.load(source[r["id"]])
    a, b = np.array(r["spans"]).T * 160
    signal = y[a[0] : b[-1]].copy()
    signal *= 0.80 / max(np.max(np.abs(signal)), 1e-7)
    bins = 400
    v = np.max(np.abs(signal[: len(signal) // bins * bins]).reshape(bins, -1), axis=1)
    for key, size in [
        ("early", 1600),
        ("first", b[0] - a[0]),
        ("two", b[1] - a[0]),
        ("all", len(signal)),
    ]:
        z = signal[:size].copy()
        z[:64] *= np.linspace(0, 1, 64)
        z[-64:] *= np.linspace(1, 0, 64)
        sf.write(
            OUT / f"{ref}-{key}.wav", np.pad(z, (1920, 1920)), 16000, subtype="PCM_16"
        )
    return {
        "ref": ref,
        "by": author,
        "license": license.replace("https://creativecommons.org/licenses/", "").strip(
            "/"
        ),
        "count": len(a),
        "pace": int((a[1] - a[0]) / 16),
        "onsets": ((a - a[0]) / 16).astype(int).tolist(),
        "end": ((b - a[0]) / 16).astype(int).tolist(),
        "wave": np.round(np.sqrt(v) * 90).astype(int).tolist(),
    }


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    with (features.OUT / "features.pkl").open("rb") as f:
        rows = pickle.load(f)
    source = {r["id"]: r for r in features.solo()}
    con = sqlite3.connect(f"file:{features.DATA}/corvid.db?mode=ro", uri=True)
    g = defaultdict(list)
    for r in rows:
        if 2 <= len(r["spans"]) <= 5:
            g[r["bird"], r["date"], r["site"], r["device"]].append(r)
    pairs = []
    clips = {}
    for (bird, day, _, _), rs in sorted(g.items()):
        for a, b in combinations(sorted(rs, key=lambda r: len(r["spans"])), 2):
            if len(a["spans"]) == len(b["spans"]):
                continue
            for r in (a, b):
                if r["id"] not in clips:
                    clips[r["id"]] = clip(r, source, con)
            pairs.append({"bird": bird, "date": day, "a": a["id"], "b": b["id"]})
    con.close()
    assert len(pairs) == 140 and len(clips) == 167
    trend = HERE.parent / "0149-stop-by-time-or-count"
    rates = json.loads((trend / "check.json").read_text())["rates"]
    model = json.loads((trend / "results.json").read_text())["test"]
    for k, d in rates.items():
        for cell, forecast in zip(d.values(), model[k]["strata"]):
            assert abs(cell["mean"] - forecast["observed"]) < 1e-8
            cell["clock"] = forecast["predicted"]
    template = (HERE / "report.html").read_text()
    payload = json.dumps(
        {"pairs": pairs, "clips": clips, "rates": rates}, ensure_ascii=False
    ).replace("<", "\\u003c")
    (OUT / "index.html").write_text(template.replace("/*payload*/null", payload))
    print(len(clips), "recordings", len(pairs), "pairs")


if __name__ == "__main__":
    main()
