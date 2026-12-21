"""Activity features for one spatial position from a stereo recording."""

import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0207-matched-pace"))
from projection import F, db, here, match, projected, save, signature, unit

# isort: split
from measure import combine, compare, score
from replay import sound

OUT = F.DATA / "experiments" / HERE.name

__all__ = ["combine", "compare", "match", "save", "score", "sound"]


def sources(r, bounds, side=0, minimum=2):
    # Select reference notes outside the entire marked regions, in mixed audio.
    out = []
    for j in [side, 1 - side]:
        available = []
        for row in r["streams"][j]["spans"]:
            a, b, _p, _l, q = row
            if q < -3.5 or not 11 <= b - a <= 78:
                continue
            if any(a < y + 100 and b > x - 100 for x, y in bounds):
                continue
            available.append(row)
        ref = sorted(
            available,
            key=lambda row: min(
                min(abs(row[2] - x), abs(row[2] - y)) for x, y in bounds
            ),
        )[:12]
        if len(ref) < minimum:
            return None
        out.append(ref)
    return out


def templates(x, refs):
    freq = []
    band = []
    energy = []
    norms = []
    levels = []
    for rows in refs:
        powers = []
        vs = []
        for a, b, p, *_ in rows:
            w, v = signature(x[max(0, p - 7) * 160 : (p + 8) * 160])
            powers.append(w[2:-2].mean(0))
            vs.append(v[2:-2].mean(0))
        power = np.stack(powers)
        vectors = np.stack(vs)
        levels.append(np.median(db(power.sum((1, 2)))))
        norm = np.maximum(power.sum((1, 2), keepdims=True), 1e-12)
        wt = 1 / np.sqrt(norm)
        direction = (vectors * wt[..., None]).sum(0)
        freq.append(unit(direction))
        band.append(unit(direction.sum(1)))
        energy.append((power * wt).sum(0))
        norms.append((power, vectors))
    freq = np.stack(freq)
    band = np.stack(band)
    leak = []
    base = []
    for i, (w, v) in enumerate(norms):
        s = here(band, w, v)
        a = projected(w, v, freq)
        base.append(np.median(db(s[i])))
        leak.append(np.median(db(a[1 - i]) - db(a[i])))
    spec = np.sqrt(np.stack(energy))
    spec /= np.sqrt((spec**2).sum((1, 2), keepdims=True) + 1e-12)
    return {
        "freq": freq,
        "band": band,
        "spectrum": spec,
        "base": np.array(base),
        "levels": np.array(levels),
        "leak": np.array(leak),
    }


def moving(x, n):
    return uniform_filter1d(x, n, axis=-1)


def features(z, cal, wv=None):
    w, v = signature(z) if wv is None else wv
    proto = cal["band"]
    weighted = here(proto, w, v)
    m = w.sum((1, 2))
    residual = projected(w, v, cal["freq"])
    level = cal["levels"][:, None]
    ref = cal["base"][:, None]
    leakage = cal["leak"][::-1, None]
    spectral = np.einsum("tfk,sfk->st", np.sqrt(w), cal["spectrum"]) / np.sqrt(
        m[None] + 1e-12
    )
    direction = np.einsum("tfka,sfa->st", v, proto) / (m[None] + 1e-12)
    distances = np.einsum("sfk,sfk->sf", proto, proto[::-1]).mean(1)
    sharp = np.maximum(residual - residual[::-1] * 10 ** (leakage / 10), 0)
    # No absolute time, motif, ordinal position or sample count features.
    parts = []
    for n in [5, 17]:
        mix = db(moving(m, n))[None]
        a = db(moving(weighted, n))
        b = db(moving(residual, n))
        parts.extend(
            [
                a - ref,
                b - level,
                mix - level,
                a - mix,
                b - mix,
                b - b[::-1] - leakage,
                a - a[::-1],
                db(moving(sharp, n)) - level,
                moving(spectral, n),
                moving(direction, n),
                moving(direction - direction[::-1], n),
                moving(spectral - spectral[::-1], n),
            ]
        )

    def shifted(x, k):
        t = np.arange(x.shape[1])
        return x - x[:, np.clip(t + k, 0, len(t) - 1)]

    for k in [-12, 12]:
        parts.extend([shifted(parts[i], k) for i in [0, 1, 10]])
    parts.extend(
        [
            np.tile(val, (1, len(w)))
            for val in [leakage, distances[:, None], ref - level, level - level[::-1]]
        ]
    )
    return np.clip(np.stack(parts, axis=-1), -75, 75).astype("f")


def onsets(binary, minlen=10, gap=8):
    a, b = np.where(np.diff(np.r_[0, binary, 0]))[0].reshape(-1, 2).T
    if not len(a):
        return []
    split = a[1:] - b[:-1] >= gap
    return [
        int(i)
        for i, j in zip(a[np.r_[True, split]], b[np.r_[split, True]])
        if minlen <= j - i <= 78
    ]


def probabilities(model, x):
    p = model.predict_proba(x.reshape(-1, x.shape[-1]))[:, 1].reshape(x.shape[:2])
    return moving(p, 4)


def train_model(x, y):
    from sklearn.ensemble import HistGradientBoostingClassifier

    return HistGradientBoostingClassifier(
        max_leaf_nodes=15,
        max_iter=80,
        learning_rate=0.1,
        l2_regularization=5,
        min_samples_leaf=40,
        early_stopping=False,
        random_state=208,
    ).fit(x, y)
