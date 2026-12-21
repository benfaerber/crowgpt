"""Build a self-contained labelled comparison of tempo-matched Xeno-canto excerpts."""

import base64
import hashlib
import io
import json
import pickle
import sqlite3

import numpy as np
import soundfile as sf
from checks import matched
from measure import HERE, OUT, decode, scan


def excerpt(r, y, gain):
    a, b = r["spans"].T
    n = min(len(a), 6)
    lo = a[0] * 160
    files = {}
    for tag, stop in [("early", a[2] + 12), ("whole", b[2]), ("context", b[n - 1])]:
        signal = y[lo : stop * 160].copy() * gain
        signal[:64] *= np.linspace(0, 1, 64)
        signal[-64:] *= np.linspace(1, 0, 64)
        buf = io.BytesIO()
        sf.write(buf, np.pad(signal, 1600), 16000, format="WAV", subtype="PCM_16")
        files[tag] = base64.b64encode(buf.getvalue()).decode()
    signal = y[lo : b[n - 1] * 160]
    size = 480
    wave = np.max(abs(signal[: len(signal) // size * size].reshape(size, -1)), axis=1)
    return {
        "n": len(a),
        "start": ((a[:n] - a[0]) * 10).tolist(),
        "end": ((b[:n] - a[0]) * 10).tolist(),
        "files": files,
        "wave": np.rint(np.sqrt(wave * gain) * 100).astype(int).tolist(),
    }


def main():
    db = sqlite3.connect(f"file:{scan.DATA}/corvid.db?mode=ro", uri=True)
    samples = []
    used = set()
    for lead in [1, 0]:
        rows = pickle.loads((OUT / f"whole-{lead}.pkl").read_bytes())

        def key(pair):
            a, b = pair
            text = f"{a['rid']}|{a['spans'][0, 0]}|{b['spans'][0, 0]}"
            return hashlib.sha256(text.encode()).digest()

        for a, b in sorted(matched(rows), key=key):
            if a["k"] != 3 or not (a["clean"] and b["clean"]) or a["who"] in used:
                continue
            ref, by, lic, raw = db.execute(
                "select source_ref,recordist,license,raw from recordings where id=?",
                (a["rid"],),
            ).fetchone()
            if '"rmk"' not in raw:
                continue
            y = decode("test", a["rid"])
            gain = 0.86 / max(
                np.max(abs(y[r["spans"][0, 0] * 160 : r["spans"][-1, 1] * 160]))
                for r in (a, b)
            )
            samples.append(
                {
                    "lead": lead,
                    "ref": ref,
                    "by": by,
                    "lic": lic,
                    "clips": [excerpt(r, y, gain) for r in (a, b)],
                }
            )
            used.add(a["who"])
            if sum(s["lead"] == lead for s in samples) == 5:
                break
    db.close()
    assert len(samples) == 10
    html = (
        (HERE / "report.html")
        .read_text()
        .replace("/*clips*/[]", json.dumps(samples).replace("<", "\\u003c"))
    )
    dest = OUT / "report"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "index.html").write_text(html)
    print([(s["lead"], s["ref"], [c["n"] for c in s["clips"]]) for s in samples])


if __name__ == "__main__":
    main()
