"""Attach synchronized acoustic trajectories to previously frozen visual marks."""

import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0266-unseen-moments"))
sys.path.insert(0, str(HERE.parent / "0253-when-the-call-ends"))

# isort: split
from observations import HERE as VISUAL
from observations import clips, read
from profiles import DATA, Run, measure, summaries

# isort: split
from voice_transfer import hand_models
from windows import LENGTH, SR, STEP, B, decode, offset, represent

OUT = DATA / "experiments" / HERE.name
SIGNAL = ("level", "strong", "regular", "middle")
MODEL = ("reviewed", "any_crow")
KEEP = SIGNAL + MODEL


def load_scores(r, wave, dt, model, path):
    selected = np.arange(0, len(wave) - LENGTH + 1, STEP, dtype=int)
    clock = (selected + LENGTH / 2) / SR + dt
    use = np.zeros(len(clock), dtype=bool)
    for q in r["touch"]:
        if q["eligible"]:
            use |= (clock >= q["on"] - 1.1) & (clock <= q["off"] + 1.5)
    if not np.any(use):
        return None
    idx = selected[use]
    if not path.is_file():
        x = np.stack([represent(wave[i : i + LENGTH]) for i in idx])
        assert np.isfinite(x).all()
        tmp = path.with_suffix(f".{os.getpid()}.new.npz")
        np.savez(tmp, x=x, idx=idx)
        tmp.replace(path)
    with np.load(path) as z:
        assert np.array_equal(idx, z["idx"])
        x = z["x"]
    return clock[use], {k: model[k].decision_function(x) for k in MODEL}


def profile(r, model):
    clip = r["clip"]
    wave = decode(clip.audio)
    assert np.isfinite(wave).all()
    if len(wave) < LENGTH or np.ptp(wave) < 1e-8:
        return None
    a0, v0 = offset(clip.audio, "a:0"), offset(clip.video, "v:0")
    dt = float(np.nan_to_num(a0 - v0))
    audio_sha = hashlib.sha256(wave.tobytes()).hexdigest()
    path = OUT / f"{r['deck']}-{r['no']:03}-{audio_sha[:12]}.npz"
    z = measure(wave)
    times = z.pop("time") + dt
    z["strong"] = ((z["regular"] > 3) & (z["middle"] > 3)).astype(float)
    result = load_scores(r, wave, dt, model, path)
    assert result is not None
    clock, s = result
    for k, v in s.items():
        z[k] = np.interp(times, clock, v)
    duration_error = len(wave) / SR - clip.duration_s
    clean = bool(
        np.isfinite(a0 - v0) and abs(dt) <= 0.10 and abs(duration_error) <= 0.25
    )
    return r | {
        "time": times,
        "z": z,
        "audio_sha": audio_sha,
        "dt": dt,
        "clean": clean,
        "duration_error": duration_error,
    }


def delta(r, t):
    pre = summaries(r, t, -0.35, -0.05, KEEP)
    post = summaries(r, t, 0.05, 0.35, KEEP)
    if pre is not None and post is not None:
        return post - pre


def annotations():
    lock = json.loads((VISUAL / "results.json").read_text())
    assert lock["replay"]["exact_matches"] == 0
    OUT.mkdir(exist_ok=True, parents=True)
    os.environ.setdefault("MPLCONFIGDIR", str(OUT / "mpl"))
    g = [
        r
        for tag in "DP"
        for r in clips(read(tag))
        if any(q["eligible"] for q in r["touch"])
    ]
    g.sort(key=lambda r: not any(q["grade"] == "I" for q in r["touch"]))
    seen = set()
    output = []
    count = {
        "clips": len(g),
        "constant": 0,
        "eligible_joins": 0,
        "constant_joins": 0,
        "window_lost": 0,
    }
    with Run("0267 Two contact boundaries", ["measure"]).stage("measure") as stage:
        B.init()
        model = hand_models()
        for i, r in enumerate(g, 1):
            n = sum(q["grade"] == "I" and q["eligible"] for q in r["touch"])
            count["eligible_joins"] += n
            s = profile(r, model)
            if s is None:
                count["constant"] += 1
                count["constant_joins"] += n
            else:
                if n:
                    assert s["audio_sha"] not in seen
                    seen.add(s["audio_sha"])
                for q in r["touch"]:
                    if not q["eligible"]:
                        continue
                    if delta(s, q["on"]) is None or delta(s, q["off"]) is None:
                        if q["grade"] == "I":
                            count["window_lost"] += 1
                        continue
                    output.append(
                        q
                        | {
                            "r": s,
                            "key": s["key"],
                            "uploader": s["uploader"],
                            "kind": s["kind"],
                            "deck": s["deck"],
                        }
                    )
            stage.update(i, len(g))
    assert count["eligible_joins"] == lock["replay"]["new_landmarks"]
    return output, count
