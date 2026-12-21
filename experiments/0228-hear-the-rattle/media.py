"""Build sound, timing and frequency views from the exact 0227 pulse marks."""

import base64
import io
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image
from scipy.fft import rfft
from scipy.ndimage import gaussian_filter
from scipy.signal import butter, sosfiltfilt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0227-rattle-endings"))
sys.path.insert(0, str(HERE.parent / "0221-what-the-model-hears"))
from render import BEFORE, SR, WIDTH, build, jitter, pieces
from render import OUT as PROBES
from track import OUT as ANALYSIS
from track import F, choose, hooded, labeled, sound, trace

OUT = F.DATA / "experiments" / HERE.name
DIR = OUT / "report"

CHOICES = [
    (
        32,
        "sequence",
        "Rattle, glide, click",
        "L.C.",
        "Listen for the low note as the rattling stops. A separate, sharp click follows. Choose Ending to replay just that transition.",
    ),
    (
        1,
        "unmarked",
        "A note hidden in plain sight",
        "Mave",
        "The recordist describes a rattle. A low tone also bends down at the end. Switch to Low band to hear the lower frequencies on their own.",
    ),
    (
        41,
        "slow",
        "A longer wait between pulses",
        "L.C.",
        "The gaps grow toward the end. Try Beat guide at quarter speed to hear their timing without the sound of the bird.",
    ),
    (
        -11,
        "american",
        "An American Crow rattle",
        "American Crow",
        "A rattle marked in the American Crow labels. Listen for the rapid beat. The search found no clear falling track in the next 180 milliseconds.",
    ),
    (
        22,
        "faster",
        "When the rhythm speeds up",
        "Fledgling",
        "A young bird in the recording notes. The interior gaps get shorter here, with one particularly long gap near the middle. The overall trend has exceptions.",
    ),
    (
        2,
        "overlap",
        "Two sounds overlap",
        "Mave",
        "A later glide is still audible when the detector marks a click. The recording cannot tell us whether one bird produced both.",
    ),
    (
        11,
        "miss",
        "A missed ending",
        "L.C.",
        "The recordist heard a coo and a click. Our tracker found a click but no continuous falling line. A missing mark can also mean that other sounds got in the way.",
    ),
    (
        43,
        "extra",
        "The notes say rattle",
        "L.C.",
        "The description mentions a rattle directed at another crow. Compare the ending with the first example. The glide and click here were found from the audio.",
    ),
]


def wav(x):
    x = np.asarray(x, dtype="d").copy()
    fade = min(len(x) // 2, 128)
    x[:fade] *= np.linspace(0, 1, fade)
    x[-fade:] *= np.linspace(1, 0, fade)
    y = x * 0.84 / (np.max(abs(x)) + 1e-12)
    f = io.BytesIO()
    sf.write(f, y, SR, format="WAV", subtype="PCM_16")
    return base64.b64encode(f.getvalue()).decode()


def spectrum(y):
    # Same horizontal time coordinate as the player. Expand the low frequency range.
    at = np.round(np.linspace(0, len(y), 1200)).astype(int)
    frames = np.pad(y, 192)[at[:, None] + np.arange(384)]
    power = abs(rfft(frames * np.hanning(384), n=1024, axis=1)) ** 2
    hz = np.geomspace(6500.0, 250.0, 360)
    loc = hz * 1024 / 16000
    i = loc.astype(int)
    s = power[:, i] * (1 + i - loc) + power[:, i + 1] * (loc - i)
    v = 10 * np.log10(gaussian_filter(s, (0.6, 0.5)) + 1.0e-14)
    peak = np.percentile(v, 99.985)
    x = np.clip((v - peak + 57) / 56, 0, 1)
    snr = np.clip((v - np.percentile(v, 15, axis=0) - 3) / 37, 0, 1)
    val = 0.58 * x + 0.42 * snr
    knots = [0, 0.23, 0.53, 0.76, 0.94, 1]
    colors = np.array(
        [
            [11, 25, 34],
            [20, 48, 62],
            [43, 116, 127],
            [110, 195, 173],
            [234, 235, 177],
            [255, 254, 238],
        ]
    )
    rgb = np.stack([np.interp(val.T, knots, u) for u in colors.T], axis=2)
    buf = io.BytesIO()
    Image.fromarray(rgb.astype("uint8")).save(
        buf, format="JPEG", quality=90, subsampling=0
    )
    return base64.b64encode(buf.getvalue()).decode()


def beat_guide(n, beats):
    y = np.zeros(n)
    t = np.arange(400) / SR
    mark = np.sin(t * 2 * np.pi * 1260) * np.minimum(t * 900, 1) * np.exp(-150 * t)
    for k in beats:
        j = k - 48
        end = min(n, j + len(t))
        y[j:end] = mark[: end - j]
    return y


def track(y, beats, options, slug, **extra):
    times = (np.array(beats) / 16).tolist()
    return dict(
        slug=slug,
        duration=len(y) / 16,
        pulses=times,
        spec=spectrum(y),
        sounds={k: wav(v) for k, v in options.items()},
        **extra,
    )


def illustration(r, tr, meta, y, slug):
    t = r["train"]
    peaks = np.array(t["pulses"]) * 32
    start = max(0, peaks[0] - 3520)
    clip = y[start : peaks[-1] + 8160]
    pulses = peaks - start
    gap = np.diff(pulses) / 16
    low = sosfiltfilt(
        butter(4, [265, 920], btype="bandpass", fs=16000, output="sos"), clip
    )
    label = tr["after_long"] or {}
    line = []
    if label.get("fall"):
        at = pulses[-1] + np.arange(20, 301, 4) * 16
        c, hz = trace(clip, at)
        ix = choose(c, hz)
        assert int((at[ix[0]] - pulses[-1]) / 16) == label["start"]
        line = [[int(at[k] // 16), round(hz[k])] for k in ix]
    event = tr["after_click"]
    return track(
        clip,
        pulses,
        {"full": clip, "low": low, "beats": beat_guide(len(clip), pulses)},
        slug,
        earlier=float(gap[1:4].mean()),
        later=float(gap[-4:-1].mean()),
        line=line,
        drop=([round(label["hz1"]), round(label["hz2"])] if line else None),
        click=event["gap"] if event else None,
        **meta,
    )


def timing(r, y, meta):
    p = np.array(r["train"]["pulses"]) * 32
    j = (len(p) - 8) // 2
    selected = p[j : j + 8]
    pieces8 = pieces(y, selected)
    z = selected - selected[0]
    rng = np.random.default_rng(221 + r["id"])
    positions = {
        "original": z,
        "uneven": jitter(rng, z[-1]),
        "even": np.rint(np.linspace(0, z[-1], 8)).astype(int),
    }
    tracks = []
    for key, pos in positions.items():
        wav3 = build(pieces8, pos)
        a = (3 * SR - int(pos[-1]) - WIDTH) // 2
        clip = wav3[a - 2400 : a + int(pos[-1]) + WIDTH + 2400]
        beats = pos + 2400 + BEFORE
        data = track(
            clip,
            beats,
            {"full": clip, "beats": beat_guide(len(clip), beats)},
            key,
            **meta,
        )
        tracks.append(data)
    assert len({v["duration"] for v in tracks}) == 1
    scores = next(
        t["scores"]
        for t in json.loads((PROBES / "variants.json").read_text())
        if t["id"] == r["id"]
    )
    return {
        "tracks": tracks,
        "scores": {key: scores[key] for key in ["observed", "even", "jitter"]},
    }


def collect():
    groups = {"test": hooded(1, 8), "american": labeled(8)}
    db = sqlite3.connect(f"file:{F.DATA}/corvid.db?mode=ro", uri=True)
    readings = json.loads((ANALYSIS / "traces.json").read_text())
    natural = []
    for index, slug, title, name, note in CHOICES:
        group = "test" if index >= 0 else "american"
        r = groups[group][abs(index)]
        tr = readings[group][abs(index)]
        assert r["id"] == tr["id"]
        ref, author, day, license = db.execute(
            "select source_ref,recordist,date,license from recordings where id=? and source='xeno_canto'",
            (r["id"],),
        ).fetchone()
        assert (
            str(ref).isdigit()
            and license == "https://creativecommons.org/licenses/by-nc-sa/4.0/"
        )
        meta = {
            "credit": author,
            "date": day,
            "ref": str(ref),
            "license": license,
            "bird": "Hooded Crow" if index >= 0 else name,
            "name": name,
        }
        y = sound(r)
        natural.append(
            illustration(r, tr, meta | {"title": title, "note": note}, y, slug)
        )
        if index == 32:
            lab = timing(r, y, meta)
    db.close()
    return {"natural": natural, "lab": lab}


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    data = collect()
    (OUT / "audio.json").write_text(
        json.dumps(data, ensure_ascii=False, allow_nan=False)
    )
    for g in data["natural"]:
        print(g["slug"], round(g["duration"]), len(g["pulses"]), g["drop"], g["click"])
    print("scores", data["lab"]["scores"])


if __name__ == "__main__":
    main()
