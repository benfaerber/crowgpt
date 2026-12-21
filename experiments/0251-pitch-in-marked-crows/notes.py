"""Sample time within the same call, then across calls in one recording."""

import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0246-nest-soundscapes"))
from sequence import (
    RATE,
    avg,
    baseline,
    db,
    diff,
    features,
    gaussian_filter1d,
    ordering,
)

# isort: split
from marked import DATA, Run, read, rows
from micro import micro
from nest import SR
from paired import paired_stats
from period import measure

OUT = DATA / "experiments" / HERE.name


def trace_audio(y):
    """Frame grid at 5 ms, 30-second chunks with one-second handles."""
    n = len(y) * RATE // SR
    parts = []
    for s in range(0, n, 30 * RATE):
        skip = RATE if s else 0
        stop = min(s + 30 * RATE, n)
        h = micro(y[(s - skip) * (SR // RATE) : (stop + RATE) * (SR // RATE)])
        parts.append({k: h[k][skip : skip + stop - s] for k in ("pitch", "conf", "e")})
    a = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    level = gaussian_filter1d(db(a["e"][:, 3:6].sum(1)), 3)
    assert len(level) == n and np.isfinite(level).all()
    return a | {"level": level, "noise": baseline(level), "near": np.ones_like(level)}


def study(x, sel, y, check=True):
    d = features(x, sel)
    if check:
        d["acf"], d["free"] = np.array([measure(y, v) for v in sel]).reshape(-1, 2).T
        d["concordant"] = np.where(
            abs(d["free"] - d["pitch"]) <= 15, d["pitch"], np.nan
        )
    return d


def measure_row(r):
    y = read(r, SR)
    x = trace_audio(y)
    # 0139 times are starts of 32 ms frames every 10 ms.
    # Round their centers to the nearest pitch frame before cropping.
    sel = [np.arange(2 * i + 3, 2 * j + 3) for i, j in r["spans"]]
    assert all(len(v) > 0 and v[-1] < len(x["pitch"]) for v in sel)
    return {
        k: r[k]
        for k in ("id", "bird", "sex", "age", "date", "territory", "count", "label")
    } | {"d": study(x, sel, y)}


def extract():
    g = [
        r
        for r in rows()
        if not r["series"] and r["label"] in ("call", "beg") and r["spans"]
    ]
    OUT.mkdir(exist_ok=True, parents=True)
    with (
        Run("0251 marked pitch", ["estimate"]).stage("estimate") as stage,
        ProcessPoolExecutor(5) as pool,
    ):
        h = []
        for i, r in enumerate(pool.map(measure_row, g), 1):
            h.append(r)
            if i % 20 == 0 or i == len(g):
                stage.update(i, len(g))
    (OUT / "notes.pkl").write_bytes(pickle.dumps(h, protocol=5))
    return h


def load():
    p = OUT / "notes.pkl"
    return pickle.loads(p.read_bytes()) if p.exists() else extract()


def segment(d, i):
    s = {k: v[i] for k, v in d.items()}
    if len(i):
        s["gap"] = np.r_[np.inf, s["start"][1:] - s["end"][:-1]]
    return s


def metrics(d):
    p = d["pitch"]
    n = len(p)
    i, j = np.indices((n, n))
    a = d["mean"]
    w = d["length"]
    out = {
        k: ordering(d[k])
        for k in (
            "pitch",
            "tight",
            "acf",
            "free",
            "concordant",
            "mean",
            "peak",
            "length",
            "snr",
            "conf",
            "upper",
            "on",
            "off",
        )
        if k in d
    }
    out.update(
        near_level=ordering(p, abs(a[i] - a[j]) <= 1),
        near_length=ordering(p, abs(w[i] - w[j]) < 0.05),
        adjacent=ordering(p, j == i + 1),
        nonadjacent=ordering(p, j > i + 1),
        middle=ordering(p, (i > 0) & (j < n - 1)),
        first_last=ordering(p, (i == 0) & (j == n - 1)),
        gap_order=ordering(d["gap"][1:]),
        shift_hz=diff(p),
        within_hz=avg(d["fall"]),
        mean_hz=avg(p),
        proportion_rise=avg(
            np.where(np.isfinite(d["fall"]), 0.5 + 0.5 * np.sign(d["fall"]), np.nan)
        ),
    )
    return out


def describe(x, test=False):
    z = np.asarray(x)
    a = z[np.isfinite(z)]
    return paired_stats(a, test) if len(a) else {"n": 0}


def rankstat(x, test=False):
    a = describe(np.asarray(x) - 0.5, test)
    if a["n"]:
        a["rank"] = a.pop("mean") + 0.5
        a["median"] += 0.5
        for k in ["ci", "leave_one_range"]:
            if k in a:
                a[k] = np.asarray(a[k]) + 0.5
    return a


def summarize(v, test=False):
    if not v:
        return {}
    return {
        k: (describe if k.endswith("_hz") else rankstat)(
            [r[k] for r in v], test and k == "pitch"
        )
        for k in v[0]
    }


def combine(v):
    return {k: avg([r[k] for r in v]) for k in v[0]}


if __name__ == "__main__":
    extract()
