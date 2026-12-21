"""Bundle locally held media with the computed results. No network dependencies."""

import base64
import io
import json
import subprocess

from examples import HERE, OUT
from PIL import Image


def source(prefix, name="results.json"):
    (folder,) = HERE.parent.glob(prefix + "-*")
    return json.loads((folder / name).read_text())


def stats():
    a = source("0254")
    b = source("0255")
    c = source("0255", "audit.json")
    v = source("0257")["primary"]
    w = source("0260")["primary"]
    q = source("0261")["primary"]
    y = source("0262")["original"]

    def point(name, r, k="strong", offset=0):
        low, high = r["ci"]
        return {
            "title": name,
            "value": r["rank"],
            "low": low + offset,
            "high": high + offset,
        }

    d = a["primary"]["strong"]
    e = b["primary"]
    return {
        "rank": [
            point("Human audio labels", d | {"ci": d["stats"]["ci"]}, offset=0.5),
            point("Video · within 1 dB", e["strong"]),
            point("Video · distinct windows", c["optimal"]["strong"]),
            point("Video · shifted labels", c["shift"]["strong"]),
            point("Learned audio score", e["reviewed"]),
            point("Combined score", e["augmented"]),
        ],
        "sets": [r["strong"]["rank"] for r in b["decks"].values()],
        "videos": e["clips"],
        "groups": e["uploaders"],
        "audio_files": a["primary"]["cells"],
        "n": c["optimal"]["count"],
        "delta": e["augmented_vs_reviewed"],
        "timing": [
            {
                "start": r["first"]["mean"],
                "end": r["final"]["mean"],
                "n": r["sequences"],
                "units": r["units"],
                "gap": r["gap"]["mean"],
                "ci": r["slow"]["ci"],
            }
            for r in (v, w)
        ],
        "fast": [y[s]["quick"] for s in ("held_out", "earlier")],
        "baseline": y["earlier"]["comparators"]["activity"],
        "forecast": [q[k]["accuracy"] for k in ("time", "change")],
        "primary": q["passes"],
    }


def verify(g):
    assert len(g) == 5
    for z in g:
        assert abs(z["rows"][0]["db"] - z["rows"][1]["db"]) <= 1.000001
        for r in z["rows"]:
            pic = base64.b64decode(r["spectrogram"].split(",")[1], validate=True)
            img = Image.open(io.BytesIO(pic))
            assert img.size == (661, 451)
            img.verify()
            raw = base64.b64decode(r["media"].split(",")[1], validate=True)
            a = json.loads(
                subprocess.run(
                    [
                        "ffprobe",
                        "-v",
                        "error",
                        "-show_streams",
                        "-show_format",
                        "-of",
                        "json",
                        "pipe:0",
                    ],
                    input=raw,
                    capture_output=True,
                    check=True,
                    timeout=10,
                ).stdout
            )
            assert sorted(s["codec_type"] for s in a["streams"]) == (
                ["audio", "video"] if z["video"] else ["audio"]
            )
            if z["video"]:
                assert abs(float(a["format"]["duration"]) - z["duration"]) < 0.06
            decoded = subprocess.run(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-v",
                    "error",
                    "-threads",
                    "1",
                    "-i",
                    "pipe:0",
                    "-vn",
                    "-ac",
                    "1",
                    "-ar",
                    "48000",
                    "-f",
                    "s16le",
                    "pipe:1",
                ],
                input=raw,
                capture_output=True,
                check=True,
                timeout=15,
            ).stdout
            assert abs(len(decoded) / 96000 - z["duration"]) < 0.01
            assert len(r["hz"]) == len(r["mask"]) == 42 and 0 <= r["score"] <= 1 + 1e-8


def main():
    g = json.loads((OUT / "media.json").read_text())
    verify(g)
    d = stats()
    assert not d["primary"] and d["groups"] == 43 and d["n"] == 333
    payload = json.dumps(
        {"examples": g, "results": d}, separators=(",", ":"), allow_nan=False
    )
    assert "</" not in payload
    template = (HERE / "report.html").read_text()
    assert template.count("__CROW_DATA__") == 1
    html = template.replace("__CROW_DATA__", payload)
    dest = OUT / "index.html"
    dest.write_text(html)
    print(dest, len(html), flush=True)


if __name__ == "__main__":
    main()
