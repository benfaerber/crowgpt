"""Falsification checks for the location of the extra bands."""

import pickle
from concurrent.futures import ProcessPoolExecutor
from functools import partial

import numpy as np
from scipy.fft import irfft
from sounds import HERE, OUT, Run, by, save, spectra

# isort: split
from archive import archive, process
from compare import summary
from development import development, test
from patches import HOP, read
from spectrum import FFT, MID, RATE, SR, STEP, WIN, WINDOW, frames, samples, stimulus
from windows import decode


def extra(x):
    v, p, db = frames(x, diagnostic=True)
    reg, mid = v["regular"], v["middle"]
    z = {"level": v["level"], "plain": mid > 3, "integer": reg > 3}
    for a in (1, 2, 3, 4, 6, 8):
        z["both" + str(a)] = (reg > a) & (mid > a)
    hz = v["hz"][:, None]
    for a in [-0.125, 0.0, 0.125]:
        # Move the entire local comparison left or right by one eighth of
        # a spacing. Keep the estimated spacing and the regular-band gate.
        c = hz * (MID + a)
        excess = samples(db, c) - 0.5 * (
            samples(db, c + 0.25 * hz) + samples(db, c - 0.25 * hz)
        )
        tag = "lower" if a < 0 else "upper" if a > 0 else "center"
        z[tag] = (reg > 3) & (np.mean(np.clip(excess, -18, 18), axis=1) > 3)
        if a == 0:
            assert np.array_equal(z["center"], z["both3"])
    z["alternative"] = 0.5 * (z["lower"].astype(float) + z["upper"])
    z["center_excess"] = z["center"].astype(float) - z["alternative"]
    z["spread"] = (reg > 3) & (v["support"] >= 0.75)
    z["low"] = (reg > 3) & (v["first_half"] > 3)
    z["high"] = (reg > 3) & (v["second_half"] > 3)
    # Autocorrelation at two estimated periods vs one. Normalize for gain.
    p[:, :45] = 0.0
    p[:, 465:] = 0.0
    r = irfft(p, n=FFT, axis=1)
    r /= np.maximum(r[:, :1], 1e-12)

    def corr(factor):
        j = RATE / v["hz"] * factor
        a = np.floor(j).astype(int)
        k = np.arange(len(a))
        return r[k, a] + (j - a) * (r[k, a + 1] - r[k, a])

    c1, c2 = corr(1), corr(2)
    z["twice"] = c2
    z["alternating"] = c2 - c1
    z["cycle"] = (c2 > 0.25) & (c2 > c1 + 0.05)
    z["confirmed"] = z["cycle"] & z["center"]
    return z


def describe(z, i=0):
    n = (WINDOW // 4 - WIN) // STEP + 1
    a = slice(i, i + n)
    l = z["level"][a]
    wt = 10 ** (np.maximum(l - l.max(), -70) / 20)
    wt /= wt.sum()
    return {k: wt @ v[a] for k, v in z.items() if k != "level"}


def single(x):
    return describe(extra(x))


def video(job):
    key, path, times = job
    x = decode(path)
    start = np.rint(times * SR).astype(int)
    rows = []
    for j in range(0, len(start), 100):
        z = start[j : j + 100]
        a = z[0]
        f = extra(x[a : z[-1] + WINDOW])
        rows.extend(describe(f, i) for i in (z - a) // (4 * STEP))
    return key, {k: np.array([r[k] for r in rows]) for k in rows[0]}


def cache(v, u, g):
    dest = OUT / "controls.pkl"
    if dest.exists():
        return pickle.loads(dest.read_bytes())
    a = {}
    b = {}
    c = {}
    groups = by(u, "id")
    n = len(v) + len(groups) + len(g)
    with Run("0255 Frequency controls", ["transform"]).stage("transform") as stage:
        for i, r in enumerate(v, 1):
            j = r["pos"] * HOP
            x = read(r, SR)
            a[r["sha"]] = single(x[j : j + WINDOW])
            if i % 20 == 0:
                stage.update(i, n)
        with ProcessPoolExecutor(4) as pool:
            for i, t in enumerate(
                pool.map(
                    partial(process, measure=single), groups.values(), chunksize=4
                ),
                1,
            ):
                b.update(t)
                if i % 30 == 0:
                    stage.update(len(v) + i, n)
            for i, (k, t) in enumerate(
                pool.map(video, [(r["key"], r["clip"].audio, r["t"]) for r in g]), 1
            ):
                c[k] = t
                stage.update(len(v) + len(groups) + i, n)
    dest.write_bytes(pickle.dumps((a, b, c), protocol=5))
    return a, b, c


def main():
    v = development()
    u = archive()
    g = spectra()
    a, b, c = cache(v, u, g)
    for r in g:
        r["f"].update(c[r["key"]])
        np.testing.assert_allclose(r["f"]["strong"], r["f"]["center"], atol=1e-8)
    dev = [r | a[r["sha"]] for r in v if r["age"] == "juvenile"]
    calling = [r | b[r["id"], r["start"], r["sha"]] for r in u if r["crow"]]
    for r in dev + calling:
        assert abs(r["strong"] - r["center"]) < 1e-8
    metrics = list(a[v[0]["sha"]])
    out = {
        "marked": test(dev, metrics=metrics),
        "human": test(calling, ("rec", "id"), metrics),
        "video": summary(g, fields=metrics),
        "video_sets": {k: summary(h, fields=metrics) for k, h in by(g, "deck").items()},
        "joint": summary(
            g, fields=metrics, limits={"db": 1, "regular": 2, "generic": 0.5}
        ),
        "synthetic": {
            k: single(stimulus(620, **p))
            for k, p in [
                ("base", {}),
                ("half", {"extra": 0.55}),
                ("other", {"other": 310}),
                ("rapid", {"mod": 45}),
                ("noisy", {"noise": 1}),
            ]
        },
    }
    for k in metrics:
        print(
            k,
            *(
                round(out[s][k]["rank"], 3)
                for s in ("marked", "human", "video", "joint")
            ),
        )
    save(HERE / "specific.json", out)


if __name__ == "__main__":
    main()
