"""Build a local, labelled listening guide. Every sound is embedded."""

import base64
import io
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from reading import OUT, F, read

# isort: split
from early import ROWS, marked
from make import known, sound, stereo, view

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0210-another-chance"))
from insertion import add, match
from insertion import sound as archive_audio

sys.path.insert(0, str(HERE.parent / "0212-two-copies"))
from copies import project


def wav(x):
    buf = io.BytesIO()
    sf.write(buf, x, 16000, format="WAV", subtype="PCM_16")
    return base64.b64encode(buf.getvalue()).decode()


def pips(length, parts):
    # Synthesized timing demonstration, deliberately unrelated to bird voices.
    z = np.zeros((length, 2), "f")
    for t, hz, g in zip(parts, [550, 880], [[0.8, 0.35], [0.35, 0.8]]):
        u = np.arange(1200) / 16000
        y = np.sin(2 * np.pi * hz * u) * np.exp(-43 * u) * np.minimum(u * 300, 1)
        for s in t:
            i = s * 160
            n = min(len(u), len(z) - i)
            if n > 0:
                z[i : i + n] += 0.45 * y[:n, None] * np.array(g)[None, :]
    return z


def add_track(
    db,
    slug,
    title,
    info,
    kind,
    rid,
    a,
    b,
    y,
    forecast=None,
    tracks=None,
    group="Hooded Crow",
    label=None,
):
    ref, author, license, day = db.execute(
        "select source_ref,recordist,license,date from recordings where id=? and source='xeno_canto'",
        (rid,),
    ).fetchone()
    assert str(ref).isdigit() and license.startswith("https://creativecommons.org/")
    z = y[: 160 * min(1000, max(a + b) + 110)]
    scale = 0.86 / np.max(abs(z))
    audio = {"full": wav(z * scale), "beats": wav(pips(len(z), [a, b]))}
    if tracks:
        for key, t in zip(["a", "b"], tracks):
            audio[key] = wav(t[: len(z)] * scale)
    q = io.BytesIO()
    view(z).save(q, format="PNG")
    return {
        "slug": slug,
        "title": title,
        "info": info,
        "kind": kind,
        "group": group,
        "date": day,
        "author": author,
        "license": license,
        "ref": str(ref),
        "a": a,
        "b": b,
        "forecast": forecast,
        "label": label or "Marked starts",
        "audio": audio,
        "spec": base64.b64encode(q.getvalue()).decode(),
        "duration": len(z) / 160,
    }


def natural(db):
    rows = {r["name"]: r for r in read()}
    src = known()
    text = [
        (
            "008",
            "Right on time",
            "The first two calls start 750 ms apart. B enters 320 ms after the second. A starts again exactly on the forecast beat, to the nearest 10 ms.",
        ),
        (
            "005",
            "Two interleaved rhythms",
            "B lands 45%, 48% and 48% of the way between A starts. Substitute an independent three-call solo at the same entry point and 80 of 125 also stay in the middle half for all three beats.",
        ),
        (
            "073",
            "Through an overlap",
            "B enters 370 ms into a 680 ms interval. A starts again just 10 ms before forecast and continues through two more calls.",
        ),
        (
            "077",
            "A narrow gap",
            "A second sound enters 550 ms after A’s second start. A was due 150 ms later and appears 20 ms past that forecast.",
        ),
        (
            "090",
            "A later beat",
            "In a different pair, the next A arrives 180 ms later than forecast. A late beat by itself cannot tell us what caused the delay.",
        ),
        (
            "027",
            "No further start marked",
            "B arrives 560 ms after A’s second call. No later A start was marked. A two-call run might already have ended.",
        ),
    ]
    for name, title, info in text:
        r = rows[name]
        assert r["quality"] == "C" and r["kind"] == "real"
        a = r["x"]
        b = r["y"][:3] if name == "005" else r["y"]
        forecast = 2 * a[1] - a[0] if name != "005" else None
        yield add_track(
            db,
            name,
            title,
            info,
            "Natural duet",
            r["id"],
            a,
            b,
            sound(src, r),
            forecast,
            group=" & ".join(r["birds"]),
        )
    for r in marked():
        if r["name"] not in ["12", "61"]:
            continue
        a = r["a"]
        k = sum(t < r["b"] for t in a)
        forecast = 2 * a[k - 1] - a[k - 2]
        if r["name"] == "12":
            title = "The fifth call"
            info = "The opener makes four calls. Another sound enters, then the opener makes a fifth call 50 ms later than forecast. Only the first B onset was marked in this earlier study."
        else:
            title = "A hidden ending?"
            info = "The opener has already called four times. The second sound arrives 380 ms after the fourth start. We cannot rule out a buried call. Only the first B onset was marked."
        yield add_track(
            db,
            "old" + r["name"],
            title,
            info,
            "Earlier exchange",
            r["rid"],
            a,
            [r["b"]],
            stereo(ROWS[r["rid"]]),
            forecast,
            label="Opening run and first B",
        )


def rid_for(db, ref):
    return db.execute(
        "select id from recordings where source='xeno_canto' and source_ref=?", (ref,)
    ).fetchone()[0]


def controls(db):
    g = {r["id"]: (r, a, b) for r, a, b, _ in match(1)}
    tests = json.loads((OUT.parent / "0210-another-chance/early.json").read_text())
    for slug, ref, side, e, title, info in [
        (
            "early",
            "1153033",
            1,
            50,
            "The hidden continuation",
            "Two separate runs from one recording, placed together. B enters 500 ms after the second A start. The original detector misses the next A. The new one recovers it. Play A alone to check.",
        ),
        (
            "late",
            "1153033",
            1,
            50,
            "Move only the second sound",
            "Exactly the same A track, now with B starting 1.6 seconds after A’s second call. Both detectors pick up the next A. The two versions differ only in the placement of B.",
        ),
        (
            "miss",
            "980587",
            0,
            47,
            "When both methods miss",
            "Here a real fourth call in track A is masked. Both detectors miss it when B enters 470 ms after the third A. Try track A alone, then listen to the mix again.",
        ),
    ]:
        rid = rid_for(db, ref)
        r, a, b = g[rid]
        if a["side"] != side:
            a, b = b, a
        t = next(
            q
            for q in tests
            if q["id"] == rid and q["side"] == side and q["e"] == e and q["due"]
        )
        check = t["control" if slug == "late" else "entry"]
        assert check["blind"]["valid"] and check["activity"]["valid"]
        assert check["blind"]["go"] == (slug == "late") and check["activity"]["go"] == (
            slug != "miss"
        )
        k = t["k"]
        s = archive_audio(r)
        x, y = [s[(q["start"] - 25) * 160 : (q["end"] + 25) * 160] for q in [a, b]]
        offset = a["a"][k - 1] - a["start"] + (160 if slug == "late" else e)
        mix = add(x, y, offset)[16000:]
        track = add(x, np.zeros_like(y), offset)[16000:]
        parts = [track, mix - track]
        u = [v - a["start"] + 25 for v in a["a"]]
        v = [w - b["start"] + 25 + offset for w in b["a"]]
        yield add_track(
            db,
            slug,
            title,
            info,
            "Controlled overlap",
            rid,
            u,
            v,
            mix,
            2 * u[k - 1] - u[k - 2],
            parts,
            label="Input starts before mixing",
        )
    rid = rid_for(db, "1079818")
    q = next(
        t
        for t in json.loads((OUT.parent / "0212-two-copies/copies.json").read_text())
        if t["id"] == rid and t["kind"] == "series" and t["fixed"]["twice"]
    )
    y, _ = project(archive_audio(q), q)
    a, b = [[j - q["t"][0] + 25 for j in s] for s in q["events"]]
    yield add_track(
        db,
        "double",
        "One position, counted twice",
        "Both channels contain the same waveform at a fixed level ratio. Only one stereo position is possible. The classifier still draws two rows of starts, a warning about apparent synchrony.",
        "Single position control",
        rid,
        a,
        b,
        y[16000:],
        label="Classifier output · false double detection",
    )


def main():
    db = sqlite3.connect(f"file:{F.DATA}/corvid.db?mode=ro", uri=True)
    data = [*natural(db), *controls(db)]
    db.close()
    results = json.loads(
        (HERE.parent / "0209-recovering-collisions/results.json").read_text()
    )["1"]
    metrics = {
        k: round(results[k]["timing"]["close"]["r100"] * 100)
        for k in ["blind", "outside"]
    }
    output = OUT / "report"
    output.mkdir(exist_ok=True)
    payload = json.dumps(
        {"tracks": data, "metrics": metrics}, separators=(",", ":"), allow_nan=False
    ).replace("<", r"\u003c")
    html = (HERE / "report.html").read_text().replace("__PAYLOAD__", payload)
    (output / "index.html").write_text(html)
    print(len(data), "examples", len(html), "characters")


if __name__ == "__main__":
    main()
