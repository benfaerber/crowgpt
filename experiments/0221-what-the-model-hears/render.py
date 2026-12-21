"""Create diagnostic waveform transformations for the frozen rattle classifier."""

import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soxr
from scipy.fft import irfft, rfft
from scipy.signal.windows import tukey

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0215-finding-the-suffix"))
from paired import primary, qualified, save, stats

# isort: split
import rattle
from pulse import SR, F

OUT = F.DATA / "experiments" / HERE.name
WIDTH = 42 * 16
BEFORE = 17 * 16
TAPER = tukey(WIDTH, 0.32).astype("f")


__all__ = ["build", "caw", "evaluate", "jitter", "main", "pieces", "stats", "variants"]


def pieces(y, starts):
    i = starts[:, None] + np.arange(WIDTH) - BEFORE
    return y[np.clip(i, 0, len(y) - 1)] * TAPER


def jitter(rng, last):
    # Spread a fixed surplus irregularly over seven slots, each at least 44 ms.
    minimum = 44 * 16
    spare = last - 7 * minimum
    assert spare >= 0
    interval = rng.dirichlet(np.ones(7) * 0.55) * spare + minimum
    v = np.r_[0, np.rint(np.cumsum(interval))].astype(int)
    assert v[-1] == last and np.min(np.diff(v)) >= minimum
    return v


def build(parts, pos, randomize=None):
    assert np.min(np.diff(pos)) >= WIDTH
    start = (3 * SR - int(pos[-1]) - WIDTH) // 2
    x = np.zeros(3 * SR, dtype="f")
    for u, p in zip(pos, parts):
        x[start + u : start + u + WIDTH] = p
    if randomize is not None:
        block = x[start : start + int(pos[-1]) + WIDTH]
        spec = rfft(block)
        phase = randomize.uniform(-np.pi, np.pi, len(spec))
        phase[0] = phase[-1] = 0
        y = irfft(spec * np.exp(1j * phase), n=len(block))
        block[:] = y
    return x


def caw(r):
    y = F.load(r)
    t = max(0, int(r["spans"][0][0] * 160))
    last = min(len(y) - WIDTH + BEFORE, int(r["spans"][0][1] * 160) - 240)
    return pieces(y, np.linspace(t + BEFORE, last, 8).astype(int))


def variants(y, train, control, rng):
    t = np.array(train["pulses"]) * 32
    i = (len(t) - 8) // 2
    g = t[i : i + 8]
    pos = g - g[0]
    parts = pieces(y, g)
    equal = np.rint(np.linspace(0, pos[-1], 8)).astype(int)
    regular = build(parts, pos)
    baseline = np.sum(regular**2)
    yield "observed", regular
    for _ in range(12):
        z = build(parts, jitter(rng, pos[-1]))
        assert np.isclose(np.sum(z**2), baseline, rtol=2e-5)
        yield "jitter", z
    yield "even", build(parts, equal)
    yield "reverse", build(parts[::-1], pos)
    yield "repeat", build(np.tile(parts[4], (8, 1)), pos)
    yield "slow", build(parts, pos * 2)
    yield "quick", build(parts, np.arange(8) * 44 * 16)
    yield "caw", build(caw(control), pos)
    for _ in range(3):
        yield "diffuse", build(parts, pos, randomize=rng)
    mid = (g[0] + g[-1]) // 2
    raw = np.pad(y, (3 * SR // 2, 3 * SR // 2))[mid : mid + SR * 3]
    yield "full", raw
    removed = raw.copy()
    for t0 in t:
        origin = t0 - mid + 3 * SR // 2 - BEFORE
        if 0 <= origin <= len(removed) - WIDTH:
            removed[origin : origin + WIDTH] *= 1 - TAPER
    yield "without", removed


def evaluate(job):
    r, src, control = job
    rng = np.random.default_rng(221 + r["id"])
    tr = r["train"]
    y = F.load(src)
    rows = []
    labels = []
    for label, z in variants(y, tr, control, rng):
        z = soxr.resample(z, SR, 48000)
        z = z * (0.02 / np.sqrt(np.mean(z * z) + 1e-25))
        rows.append(
            rattle.ANALYZER._return_embeddings(z[None, :].astype("f"))[0].copy()
        )
        labels.append(label)
    model = pickle.loads((rattle.OUT / "model.pkl").read_bytes())
    logit = model.decision_function(np.array(rows))
    out = {k: r[k] for k in ["id", "date", "half", "lc", "mave"]}
    out["scores"] = {
        label: float(np.mean(logit[np.array(labels) == label]))
        for label in sorted(set(labels))
    }
    d = pickle.loads((rattle.OUT / f"{r['id']}.pkl").read_bytes())
    s = model.decision_function(d["x"])
    on = [
        v
        for u, v in zip(d["start"], s)
        if u <= tr["first"] * 0.002 and u + 3 >= tr["last"] * 0.002
    ]
    off = [
        v
        for u, v in zip(d["start"], s)
        if all(
            u + 3 < a["first"] * 0.002 - 0.15 or u > a["last"] * 0.002 + 0.15
            for a in r["g"]
            if qualified(a)
        )
    ]
    if on and off:
        out["local"] = [
            float(max(on)),
            float(max(off)),
            float(np.mean(on)),
            float(np.mean(off)),
        ]
    return out


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    known = {r["id"]: r for r in F.corpus()}
    examples = pickle.loads((F.OUT / "features.pkl").read_bytes())
    jobs = []
    for r in primary(0) + primary(1):
        if r["train"] is None:
            continue
        ref = min(
            (z for z in examples if z["date"] != r["date"]),
            key=lambda z: abs(r["duration"] - z["duration"]),
        )
        ctrl = known[ref["id"]] | {"spans": ref["spans"]}
        jobs.append((r, known[r["id"]], ctrl))
    output = []
    with (
        F.Run("0221 timing probes", ["tests"]).stage("tests") as stage,
        ProcessPoolExecutor(4, initializer=rattle.init) as pool,
    ):
        for i, v in enumerate(pool.map(evaluate, jobs), 1):
            output.append(v)
            stage.update(i, len(jobs))
    save(OUT / "variants.json", output)


if __name__ == "__main__":
    main()
