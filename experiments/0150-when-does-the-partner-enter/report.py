"""Build a read-only local player for all 18 primary timing comparisons."""

import base64
import json
import sqlite3

import numpy as np
import soundfile as sf
from display import HERE, OUT, ROWS, F, colors, spec, stereo
from timing import marked

REPORT = OUT / "report"


def main():
    REPORT.mkdir(exist_ok=True, parents=True)
    con = sqlite3.connect(f"file:{F.DATA}/corvid.db?mode=ro", uri=True)
    clips = []
    for r in marked():
        if not (r["quality"] == "clear" and r["match"] and r["n"] >= 3):
            continue
        row = ROWS[r["rid"]]
        ref, by, lic = con.execute(
            "select source_ref,recordist,license from recordings where id=?",
            (r["rid"],),
        ).fetchone()
        z = stereo(row)[: (r["b"] + 320) * 160].copy()
        z *= 0.82 / max(np.max(abs(z)), 1e-7)
        z[-160:] *= np.linspace(1, 0, 160)[:, None]
        name = r["name"]
        sf.write(REPORT / f"{name}.wav", z, 16000)
        colors(spec(z), 48).resize((1500, 190)).save(REPORT / f"{name}.png")
        a = r["a"]
        clips.append(
            {
                "key": name,
                "date": r["date"],
                "ref": ref,
                "by": by,
                "license": lic,
                "desc": row["text"],
                "a": a,
                "b": r["b"],
                "end": r["end"],
                "next": 2 * a[-1] - a[-2],
                "duration": len(z) / 160,
            }
        )
    con.close()
    clips.sort(key=lambda c: c["b"] - c["end"])
    assert len(clips) == 18 and clips[0]["key"] == "12"
    html = (
        (HERE / "report.html")
        .read_text()
        .replace("/*data*/[]", json.dumps(clips).replace("<", "\\u003c"))
    )
    (REPORT / "index.html").write_text(html)
    assets = {}
    for c in clips:
        for ext, kind in [("wav", "audio/wav"), ("png", "image/png")]:
            name = c["key"] + "." + ext
            body = base64.b64encode((REPORT / name).read_bytes()).decode("ascii")
            assets[name] = f"data:{kind};base64,{body}"
    (REPORT / "crow-timing.html").write_text(
        html.replace("/*assets*/null", json.dumps(assets))
    )


if __name__ == "__main__":
    main()
