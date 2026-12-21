"""Place two independent clips on four different phases."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
for name in ["0200-the-same-caw-twice", "0204-sharing-the-beat"]:
    sys.path.insert(0, str(HERE.parent / name))
from beat import count, gap, matched, offset, runs, save, sequences
from overlay import F, choose, combine, pan_signal, power, separate, stereo

OUT = F.DATA / "experiments" / HERE.name


def clip(r):
    path, _, a, b, _ = r
    y = stereo({"path": path})
    pad = min(a[0], 25)
    y = y[(a[0] - pad) * 160 : (b[-1] + 25) * 160].copy()
    return y, int(pad), (a - a[0]).tolist()


def recover(x):
    ss = separate(x)
    if ss is None:
        return []
    r = {"id": 0, "species": "", "who": "", "det": [(0, 1000, 1)], "streams": ss}
    g = [runs(s) for s in sequences(r)]
    return [
        {k: z[k] for k in ["a", "b", "gap", "central", "consecutive"]}
        for z in matched(r, *g)
    ]


def compare(a, b):
    if max(count(a, b), count(b, a)) < 2:
        return None
    if count(a, b) < count(b, a):
        a, b = b, a
    return dict(gap=gap(a, b), **offset(a, b))


def simulate(task):
    r, s, phase, diff = task
    x, pre, a = clip(r)
    y, pad, b = clip(s)
    case = {
        "id": r[4],
        "who": r[1],
        "other": s[4],
        "alone": recover(x),
        "a": a,
        "b": b,
        "gain": diff,
        "shifts": [],
    }
    for i in range(4):
        p = phase + i * 0.25
        ticks = round(p * a[1])
        t = compare(a, [v + ticks for v in b])
        m = {"shift": ticks, "phase": p, "truth": t}
        for name, h, k in [
            ("natural", x, y),
            ("pan", pan_signal(x, False), pan_signal(y, True)),
        ]:
            amp = (10 ** (diff / 20)) * power(h, pre) / max(power(k, pad), 1e-12)
            mix = combine(h, k * amp, pre, pad, ticks)
            m[name] = recover(mix)
        case["shifts"].append(m)
    return case


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    rng = np.random.default_rng(205)
    progress = F.Run("0205 independent clocks", ["excerpts", "mixtures"])
    with progress.stage("excerpts") as stage:
        items = choose(rng)
        jobs = []
        for r in items:
            s = items[rng.integers(len(items))]
            while s[1] == r[1]:
                s = items[rng.integers(len(items))]
            jobs.append(
                (r, s, rng.uniform(0, 0.25), float(rng.choice([-6, -3, 0, 3, 6])))
            )
        stage.update(1, 1)
    data = []
    with progress.stage("mixtures") as stage, ProcessPoolExecutor(7) as pool:
        for i, row in enumerate(pool.map(simulate, jobs, chunksize=3), 1):
            data.append(row)
            if i % 20 == 0 or i == len(jobs):
                stage.update(i, len(jobs))
    save(OUT / "controls.json", data)


if __name__ == "__main__":
    main()
