"""Place a real B train at controlled times while every waveform in A stays fixed."""

import json
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0199-delayed-beat"))
from timers import OUT as STUDY
from timers import residual

# isort: split
from catalog import INPUT, MAIN, F, read
from spatial import separate, stereo
from turns import prefixes, save, sequences

OUT = STUDY.parent / HERE.name


def choose(rng, species=MAIN):
    rows = pickle.loads(
        (OUT.parent / "0160-rhythm-across-pauses/series.pkl").read_bytes()
    )
    items = []
    for r in rows:
        if r["species"] != species or r["group"] not in ("train", "test"):
            continue
        trains = [
            t
            for t in r["series"]
            if t["n"] >= 3
            and t["regular"]
            and t["similar"]
            and 30 <= min(np.diff(t["a"]))
            and max(np.diff(t["a"])) <= 110
        ]
        if not trains:
            continue
        f = read(INPUT / f"{r['rid']}.pkl")
        if sf.info(f["path"]).channels != 2:
            continue
        t = trains[rng.integers(len(trains))]
        items.append(
            (f["path"], r["who"], t["a"].astype(int), t["b"].astype(int), r["rid"])
        )
    return items


def excerpt(r, k, bird):
    path, _who, t, b, _rid = r
    audio = stereo({"path": path})
    origin = t[0] if bird else t[k - 1]
    pre = 30 if bird else min(t[k - 1] - t[max(k - 5, 0)] + 70, 550)
    post = (
        int(min(b[min(len(b) - 1, k + 3)] - origin + 80, 520))
        if not bird
        else min(int(b[min(len(b) - 1, 4)] - origin + 40), 520)
    )
    x = audio[(origin - pre) * 160 : (origin + post) * 160]
    return x, int(pre), t - origin


def pan_signal(x, other):
    return x.mean(1, keepdims=True) * np.array(
        [0.35, 1] if other else [1, 0.35], dtype="f"
    )


def power(x, p):
    # Same time-frequency range as the detector, top of first 240 ms.
    return float(
        np.sqrt(
            np.max(np.mean(x[p * 160 : (p + 24) * 160].reshape(6, -1) ** 2, axis=1))
        )
    )


def combine(x, y, pre, lead, placement):
    start = pre + placement - lead
    z = np.zeros((max(len(x), len(y) + start * 160) + 32000, 2), "f")
    z[16000 : 16000 + len(x)] = x
    z[16000 + start * 160 : 16000 + start * 160 + len(y)] += y
    return z


def resolve(ss, base, pace, due, place, e):
    if not ss:
        return {"status": "inseparable"}
    seq = list(sequences({"det": [(0, 1000, 1)], "streams": ss}))
    found = []
    for i, s in enumerate(seq):
        for j in range(1, len(s)):
            if abs(s[j][0] - base) <= 10 and abs(s[j - 1][0] - base + pace) <= 10:
                found.append((i, j))
    if len(found) != 1:
        return {"status": "prefix"}
    i, j = found[0]
    a = seq[i]
    bv = seq[1 - i]
    b = [t for t, l in bv]
    hits = [t for t in b if abs(t - base - place) <= 10]
    if not hits:
        return {"status": "reply"}
    start = a[j][0]
    elapsed = hits[0] - start if place == e else e
    if elapsed <= 0:
        return {"status": "coincident"}
    g = [p for p in prefixes(a, b, base + 1000) if p["a"] == start]
    valid = bool(
        g
        and (g[0]["entry"] == elapsed if place == e else g[0]["entry"] > elapsed)
        and 10 <= elapsed <= g[0]["pace"] - 10
        and elapsed < g[0]["wait"]
    )
    nxt = next((t for t, l in a[j + 1 :] if start + elapsed < t <= start + 120), None)
    lookup = {r[0]: r for r in ss[i]["spans"]}
    B = next(v for v in ss[1 - i]["spans"] if v[0] == hits[0])
    z = {
        "status": "ok",
        "valid": valid,
        "go": nxt is not None,
        "covered": bool(B[1] - hits[0] + elapsed > start - a[j - 1][0] - 6),
        "pace": start - a[j - 1][0],
        "level": a[j][1],
        "width": lookup[start][1] - start,
        "earlier": a[j - 1][0] - base,
        "cur": start - base,
    }
    if nxt is not None:
        triple = [lookup[t] for t in [a[j - 1][0], start, nxt]]
        z.update(raw_error=residual(triple).tolist(), next=nxt - base)
        if due and abs(nxt - base - due) <= 10:
            z.update(error=z["raw_error"])
    return z


def synthetic(r, s, k, e, gain, pan, ready):
    (x, pre, t), (y, lead, _) = ready
    if pan:
        x, y = pan_signal(x, False), pan_signal(y, True)
    y = y * (10 ** (gain / 20) * power(x, pre) / max(power(y, lead), 1e-12))
    due = int(t[k]) if k < len(t) else None
    pace = int(-t[k - 2])
    info = {
        "id": r[4],
        "other": s[4],
        "who": r[1],
        "k": k,
        "e": e,
        "gain": gain,
        "pan": pan,
        "pace": pace,
        "truth": due,
    }
    for label, p in [("entry", e), ("control", 160)]:
        z = combine(x, y, pre, lead, p)
        info[label] = resolve(separate(z), pre + 100, pace, due, p, e)
    return info


def simulate(task):
    r, s, k, e, gain = task
    ready = excerpt(r, k, False), excerpt(s, 1, True)
    return [synthetic(r, s, k, e, gain, pan, ready) for pan in (False, True)]


def conditions():
    return [
        (m["q"]["entry"] / m["q"]["pace"], m["relative"])
        for m in json.loads((STUDY / "trials.json").read_text())
        if m["species"] == MAIN and m["refs"]
    ]


def jobs(items, rng):
    targets = conditions()
    result = []
    for r in items:
        t = r[2]
        for k in [int(rng.integers(2, len(t))), len(t)]:
            s = items[rng.integers(len(items))]
            while s[1] == r[1]:
                s = items[rng.integers(len(items))]
            ratio, gain = targets[rng.integers(len(targets))]
            e = int(
                np.clip(
                    round(ratio * (t[k - 1] - t[k - 2])), 10, t[k - 1] - t[k - 2] - 10
                )
            )
            if k < len(t) and t[k] - t[k - 1] <= e:
                continue
            result.append((r, s, k, e, gain))
    return result


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(200)
    with F.Run("0200 unchanged American Crow", ["pairs"]).stage("pairs") as stage:
        items = choose(rng)
        tasks = jobs(items, rng)
        print(len(items), len(tasks), flush=True)
        stage.update(1, 1)
    result = []
    with (
        F.Run("0200 stereo counterfactual", ["mixtures"]).stage("mixtures") as stage,
        ProcessPoolExecutor(6) as pool,
    ):
        for i, g in enumerate(pool.map(simulate, tasks, chunksize=3), 1):
            result.extend(g)
            if i % 40 == 0 or i == len(tasks):
                stage.update(i, len(tasks))
    save(OUT / "mixtures.json", result)


if __name__ == "__main__":
    main()
