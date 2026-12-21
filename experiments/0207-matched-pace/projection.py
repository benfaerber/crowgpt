"""Estimate two powers by projecting away each opposite direction."""

import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0206-hidden-callers"))
from measure import clips, combine, compare, db, events, here, regions, score, signature
from replay import F, match, save
from summary206 import evaluate

OUT = F.DATA / "experiments" / HERE.name
TAGS = ["loose", "band", "bin", "clean", "contrast", "strong", "hybrid"]

__all__ = ["match", "save"]


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-10)


def projected(w, v, proto):
    opposite = proto[::-1].reshape(2, -1, 3)
    agree = (opposite[0] * opposite[1]).sum(-1)
    if len(agree) == 8:
        w, v = w.sum(2), v.sum(2)
    else:
        w, v = w.reshape(len(w), -1), v.reshape(len(v), -1, 3)
    corr = np.einsum("tfk,sfk->stf", v, opposite)
    numerator = np.maximum(w[None] - corr, 0)
    weight = (1 - agree) / (0.15 + (1 - agree) ** 2)
    return np.einsum("stf,f->st", numerator, weight)


def profile(pair):
    proto = regions(pair)
    details = []
    for x, _, q in pair:
        w, v = signature(x)
        mask = np.zeros(len(w), bool)
        for a, b, p, *_ in q["spans"]:
            mask[a - q["start"] + 25 : b - q["start"] + 25] = True
        details.append((w, v, mask))
    freq = unit(np.stack([v[mask].sum(0) for w, v, mask in details]))
    leak = []
    for i, (w, v, mask) in enumerate(details):
        e = projected(w, v, freq)[:, mask].sum(1)
        leak.append(e[1 - i] / max(e[i], 1e-10))
    return proto, freq, np.clip(leak, 0, 0.85)[::-1, None]


def energy(z, info):
    proto, freq, leak = info
    w, v = signature(z)
    band = projected(w, v, proto)
    hi = projected(w, v, freq)
    loose = here(proto, w, v)
    clean = np.maximum(hi - hi[::-1] * leak, 0)
    raw = hi - hi[::-1] * leak * 1.6
    mix = db(uniform_filter1d(w.sum((1, 2)), 5))
    return {
        "loose": loose,
        "band": band,
        "bin": hi,
        "clean": clean,
        "contrast": np.maximum(2 * hi - hi[::-1], 0),
        "strong": np.maximum(raw, 0),
        "hybrid": np.sqrt(clean * loose),
    }, mix


def detect(z, info):
    en, mix = energy(z, info)
    return {
        label: [events(e, mix, False) for e in powers] for label, powers in en.items()
    }


def simulate(task):
    r, a, b, phase = task
    pair = clips(task)
    info = profile(pair)
    out = []
    for i in range(6):
        p = phase + i / 6
        z, truth = combine(pair, p)
        q = compare(*truth)
        item = {
            "phase": float(p),
            "truth": truth,
            "central": q["central"] if q else None,
        }
        for name, pred in detect(z, info).items():
            item[name] = score(pred, truth)
        out.append(item)
    single = []
    for i, (x, t, q) in enumerate(pair):
        z = np.pad(x, ((16000, 16000), (0, 0)))
        g = detect(z, info)
        single.append(
            {
                name: {
                    "correct": len(v[i]),
                    "false": len(v[1 - i]),
                    "three": len(v[1 - i]) >= 3,
                }
                for name, v in g.items()
            }
        )
    return {
        "id": r["id"],
        "who": r["who"],
        "species": r["species"],
        "side": a["side"],
        "start": [a["start"], b["start"]],
        "trials": out,
        "single": single,
    }


def report(data, tags=TAGS):
    result = evaluate(data, tags)
    for name in tags:
        z = result[name]
        g = [s[name] for r in data for s in r["single"]]
        z["alone"] = {
            "trials": len(g),
            "three": sum(v["three"] for v in g),
            "false": sum(v["false"] for v in g),
            "correct": sum(v["correct"] for v in g),
        }
        print(
            name,
            round(z["recall"], 3),
            round(z["precision"], 3),
            z["exact"],
            z["paired"],
            round(z["found"], 3),
            z["alone"]["three"],
            z["phase_coverage"],
        )
    return result
