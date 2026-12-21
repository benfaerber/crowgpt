"""Known wet-track timings, blind recovery and calibration on isolated exemplars."""

import numpy as np
from replay import sound

# isort: split
from beat import matched, runs, sequences
from mixture import compare
from scipy.ndimage import uniform_filter1d
from spatial import db, separate, signature


def clips(task):
    r, a, b, _phase = task
    x = sound(r)
    pair = []
    for q in [a, b]:
        y = x[(q["start"] - 25) * 160 : (q["end"] + 25) * 160]
        assert len(y) == (q["end"] - q["start"] + 50) * 160
        t = [j - q["start"] for j in q["a"]]
        pair.append((y, t, q))
    return pair


def combine(pair, phase):
    (x, a, _), (y, b, _) = pair
    tick = round(phase * a[1])
    z = np.zeros((max(len(x), len(y) + tick * 160) + 32000, 2), "f")
    z[16000 : 16000 + len(x)] = x
    z[16000 + tick * 160 : 16000 + tick * 160 + len(y)] += y
    times = ([t + 125 for t in a], [t + 125 + tick for t in b])
    return z, times


def regions(pair):
    # Prototypes from the same acoustic excerpts before the imposed overlap.
    # Cannot be estimated this way for a real duet.
    profiles = []
    for x, t, q in pair:
        w, v = signature(x)
        peaks = [p - q["start"] + 25 for a, b, p, *_ in q["spans"]]
        e = uniform_filter1d(w.sum(2), 12, axis=0)[peaks]
        vec = uniform_filter1d(v.sum(2), 12, axis=0)[peaks]
        feat = np.einsum("tfi,tf->fi", vec, 1 / np.sqrt(e + 1e-10))
        feat /= np.maximum(np.linalg.norm(feat, axis=1, keepdims=True), 1e-10)
        profiles.append(feat)
    return np.stack(profiles)


def here(proto, w, v):
    delta = proto[0] - proto[1]
    score = np.einsum("tfkx,fx->tfk", v, delta) / (w + 1e-12)
    norm = np.maximum(0.5 * (delta**2).sum(1), 0.28)
    ratio = score / norm[None, :, None]
    return np.stack(
        [
            (w * np.clip((ratio * sign - 0.28) / 0.62, 0, 1)).sum((1, 2))
            for sign in [1, -1]
        ]
    )


def events(power, mix, require_pure=True):
    env = db(uniform_filter1d(power, 5))
    hi = np.percentile(mix, 99.5)
    act = env > max(np.percentile(env, 15) + 9, np.percentile(env, 99) - 13, hi - 24)
    if require_pure:
        act &= env > mix - 7
    on, off = np.where(np.diff(np.r_[0, act, 0]))[0].reshape(-1, 2).T
    if not len(on):
        return []
    sep = on[1:] - off[:-1] >= 8
    on, off = on[np.r_[True, sep]], off[np.r_[sep, True]]
    g = []
    for a, b in zip(on, off):
        if not 11 <= b - a <= 78:
            continue
        if require_pure:
            center = env[a:b] > env[a:b].max() - 6
            if np.median((env[a:b] - mix[a:b])[center]) < -3.5:
                continue
        g.append(int(a))
    return g


def derive(z, proto):
    w, v = signature(z)
    mix = db(uniform_filter1d(w.sum((1, 2)), 5))
    return [events(x, mix) for x in here(proto, w, v)]


def blind(z):
    raw = separate(z)
    if not raw:
        return [[], []]
    return [
        [t for t, l in v] for v in sequences({"streams": raw, "det": [(0, 1000, 1)]})
    ]


def score(pred, truth, swap=False):
    def count_hits(p, t):
        return sum(any(abs(a - b) <= 10 for b in p) for a in t)

    def tally(s):
        return sum(count_hits(p, t) for p, t in zip(s, truth))

    if swap and tally(pred[::-1]) > tally(pred):
        pred = pred[::-1]
    # One output onset per matched event. True starts are >=300 ms apart.
    hits = tally(pred)
    n = sum(map(len, truth))
    out = sum(map(len, pred))
    g = [runs([(a, 0) for a in v]) for v in pred]
    pairs = list(matched({"id": 0, "who": "", "species": ""}, *g))
    central = np.mean([z["central"] for z in pairs]) if pairs else None
    return {
        "hit": hits,
        "n": n,
        "out": out,
        "central": central,
        "two": all(len(v) >= 3 for v in pred),
        "exact": bool(hits == n == out),
        "pred": pred,
    }


def compare_one(case, task, options):
    r, a, b, phase = task
    out = []
    for i in range(6):
        p = phase + i / 6
        z, truth = combine(case, p)
        q = compare(*truth)
        entry = {
            "phase": float(p),
            "truth": truth,
            "central": q["central"] if q else None,
        }
        for name, f in options.items():
            entry[name] = score(f(z), truth, swap=name == "blind")
        out.append(entry)
    return {
        "id": r["id"],
        "who": r["who"],
        "species": r["species"],
        "side": a["side"],
        "start": [a["start"], b["start"]],
        "trials": out,
    }


def simulate(task):
    pair = clips(task)
    proto = regions(pair)
    return compare_one(
        pair, task, {"blind": blind, "exemplar": lambda z: derive(z, proto)}
    )
