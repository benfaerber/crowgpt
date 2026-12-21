"""Estimate sound differences using the same rule in two separate sets of videos."""

import sys
from pathlib import Path

import numpy as np
from sklearn.preprocessing import normalize

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0241-independent-displays"))
sys.path.insert(0, str(HERE.parent / "0243-learn-from-gestures"))
from replicate import AUDIO, sound
from voice_transfer import display_model, video_rows

# isort: split
from marked import by
from paired import contrasts


def decks():
    return video_rows(), video_rows(sound(), AUDIO)


def models(g):
    return {"display": display_model(g), "equal_display": display_model(g, True)}


def basis(g, match):
    clips = contrasts([r for r in g if r["kind"] == "D"], matched=match)
    rows = []
    for group in by(clips, "uploader").values():
        vectors = []
        for r in group:
            x = normalize(r["x"])
            i, j = r["i"], r["j"]
            if match:
                db = r["s"][:, -1]
                a, b = np.where(abs(db[i, None] - db[j][None, :]) <= 1)
                i, j = i[a], j[b]
            vectors.append(x[i].mean(0) - x[j].mean(0))
        rows.append(np.mean(vectors, 0))
    z = np.stack(rows)
    np.testing.assert_allclose(
        normalize(z.mean(0)[None])[0], display_model(g, match).w, atol=1e-6
    )
    return z


def alignment(g, h, match):
    a, b = basis(g, match), basis(h, match)
    ma, mb = models(g), models(h)
    k = "equal_display" if match else "display"
    u, v = ma[k].w, mb[k].w
    real = u @ v
    out = {"cosine": real, "groups": [len(a), len(b)]}
    rng = np.random.default_rng(245)
    for name, x, w in [("first", a, v), ("second", b, u)]:
        # Normalize each shuffled vector via its Gram matrix.
        q = rng.choice([-1, 1], size=(49999, len(x)))
        den = np.sqrt(np.sum((q @ (x @ x.T)) * q, 1))
        sim = q @ (x @ w) / den
        loo = normalize(x.sum(0) - x) @ w
        out[name] = {
            "null_ci": np.percentile(sim, [2.5, 97.5]),
            "p": (1 + sum(sim >= real - 1e-7)) / (len(sim) + 1),
            "leave_one": [min(loo), max(loo)],
        }
    return out
