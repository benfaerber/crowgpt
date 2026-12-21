"""Verify the media pack and emit a self-contained, local listening guide."""

import base64
import hashlib
import io
import json

import numpy as np
import soundfile as sf
from media import DIR, HERE, OUT, SR
from PIL import Image


def verify(track):
    t = track["duration"]
    p = track["pulses"]
    assert 0 < min(p) < max(p) < t and min(np.diff(p)) > 36
    assert Image.open(io.BytesIO(base64.b64decode(track["spec"]))).size == (1200, 360)
    assert not track.get("click") or p[-1] + track["click"] < t
    assert all(p[-1] <= u <= t and 250 <= hz < 1200 for u, hz in track.get("line", []))
    for name, data in track["sounds"].items():
        y, sr = sf.read(io.BytesIO(base64.b64decode(data)))
        assert sr == SR and len(y) == round(t * 16) and max(abs(y)) < 0.86
        if name == "beats":
            for pos in p:
                i = round(pos * 16)
                assert max(abs(y[i - 48 : i + 112])) > 0.75


def main():
    content = (OUT / "audio.json").read_text()
    doc = json.loads(content)
    tracks = doc["natural"] + doc["lab"]["tracks"]
    assert len({r["slug"] for r in tracks}) == 11
    for r in tracks:
        verify(r)
    assert len({(r["pulses"][0], r["pulses"][-1]) for r in doc["lab"]["tracks"]}) == 1
    DIR.mkdir(exist_ok=True, parents=True)
    target = DIR / "index.html"
    template = (HERE / "guide.html").read_text()
    assert template.count("__AUDIO__") == 1
    target.write_text(template.replace("__AUDIO__", content.replace("<", r"\u003c")))
    summary = {
        "excerpts": len(doc["natural"]),
        "edits": len(doc["lab"]["tracks"]),
        "tracks": sum(len(r["sounds"]) for r in tracks),
        "pulses": sum(len(r["pulses"]) for r in doc["natural"]),
        "audio_sha256": hashlib.sha256(content.encode()).hexdigest(),
    }
    (HERE / "results.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(summary)


if __name__ == "__main__":
    main()
