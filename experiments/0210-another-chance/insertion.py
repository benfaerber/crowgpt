"""Same-recording early-entry controls at three known phases."""

import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0208-source-attribution"))
from activity import OUT as MODEL
from activity import (
    F,
    features,
    match,
    onsets,
    probabilities,
    save,
    sound,
    sources,
    templates,
)
from measure import blind

OUT = MODEL.parent / HERE.name


def score(a, b, start, step, e, early):
    prefix = [
        i
        for i, t in enumerate(a)
        if i and abs(t - start) <= 10 and abs(a[i - 1] - (start - step)) <= 10
    ]
    if len(prefix) != 1:
        return {"prefix": False}
    i = prefix[0]
    elapsed = next((t - a[i] for t in b if t >= a[i - 1] - 50), 9999)
    found = any(abs(t - start - (e if early else 160)) <= 10 for t in b)
    wait = a[i + 1] - a[i] if i + 1 < len(a) else 999
    pace = a[i] - a[i - 1]
    test = elapsed if early else e
    valid = bool(
        30 <= pace <= 110
        and 10 <= test <= pace - 10
        and test < wait
        and (abs(elapsed + a[i] - start - e) <= 10 if early else elapsed > e)
    )
    return {
        "prefix": True,
        "found": found,
        "valid": valid,
        "elapsed": test,
        "wait": wait,
        "pace": pace,
        "go": wait <= 120,
        "delta": int(wait - pace) * 10,
    }


def assess(z, start, step, e, early, cal, model):
    pred = [onsets(p > 0.5) for p in probabilities(model, features(z, cal))]
    old = blind(z)
    choices = [score(old[i], old[1 - i], start, step, e, early) for i in [0, 1]]
    hit = [r for r in choices if r["prefix"]]
    return {
        "activity": score(*pred, start, step, e, early),
        "blind": hit[0] if len(hit) == 1 else {"prefix": False},
    }


def add(x, y, t):
    z = np.zeros((max(len(x), len(y) + 160 * t) + 48000, 2), "f")
    z[16000 : 16000 + len(x)] = x
    z[16000 + 160 * t : 16000 + 160 * t + len(y)] += y
    return z


def simulate(task):
    r, q1, q2, _ = task
    rng = np.random.default_rng(210 + int(r["id"]))
    g = sources(r, [(q["start"], q["end"]) for q in [q1, q2]], q1["side"])
    if not g:
        return []
    s = sound(r)
    out = []
    for a, b, refs in [(q1, q2, g), (q2, q1, g[::-1])]:
        t = a["a"]
        x, y = [s[(q["start"] - 25) * 160 : (q["end"] + 25) * 160] for q in [a, b]]
        cal = templates(s, refs)
        for k in [int(rng.integers(2, len(t))), len(t)]:
            step = t[k - 1] - t[k - 2]
            cur = t[k - 1] - t[0]
            due = t[k] - t[k - 1] if k < len(t) else None
            delayed = add(x, y, cur + 160)
            for p in [0.25, 0.5, 0.75]:
                e = int(np.clip(round(p * step), 10, min(step - 10, (due or 1000) - 1)))
                row = {
                    "id": r["id"],
                    "species": r["species"],
                    "who": r["who"],
                    "side": a["side"],
                    "k": k,
                    "phase": p,
                    "e": e,
                    "step": step,
                    "due": due,
                }
                for label, z in [("entry", add(x, y, cur + e)), ("control", delayed)]:
                    row[label] = assess(
                        z, cur + 125, step, e, label == "entry", cal, MODEL_FIT
                    )
                out.append(row)
    return out


def main():
    global MODEL_FIT
    MODEL_FIT = pickle.loads((MODEL / "train.pkl").read_bytes())
    jobs = match(1)
    OUT.mkdir(parents=True, exist_ok=True)
    data = []
    with (
        F.Run("0210 early entry controls", ["measure"]).stage("measure") as stage,
        ProcessPoolExecutor(6) as pool,
    ):
        for i, g in enumerate(pool.map(simulate, jobs), 1):
            data.extend(g)
            stage.update(i, len(jobs))
    save(OUT / "early.json", data)


if __name__ == "__main__":
    main()
