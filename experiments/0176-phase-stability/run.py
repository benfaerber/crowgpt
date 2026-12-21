"""Spacing cancellation with a contrast orthogonal to linear deceleration."""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0173-shared-tempo"))
from rhythm import aggregate, all_files, intervals, pulses, runs, save


def moment(d):
    a, b, c, e = np.moveaxis(
        np.lib.stride_tricks.sliding_window_view(d, 4, axis=-1), -1, 0
    )
    return ((4 * (a - b) * (c - e) - (a - c) * (b - e)) / 5).mean(-1)


def calc(t, clock):
    d = intervals(t, clock)
    n = len(d)
    center = d - d.mean()
    obs = np.mean((center[1:] + center[:-1]) ** 2)
    expect = 2 * np.mean(center**2) * (n - 2) / (n - 1)
    x = moment(d)
    return {
        "observed": obs,
        "shuffle": expect,
        "excess": obs - expect,
        "contrast": x,
        "scaled": x / d.mean() ** 2,
        "shorter_next": (np.diff(d)[1:] * np.diff(d)[:-1] < 0).mean(),
    }


def test(rows, clock):
    vals = [calc(t, clock) for f, t in rows]
    return aggregate(rows, {k: [v[k] for v in vals] for k in vals[0]})


def simulations():
    rng = np.random.default_rng(176)
    out = {}
    for name, slope, std, jitter in [
        ("renewal", 0, 50, 0),
        ("slowing", 20, 50, 0),
        ("measurement", 20, 50, 20),
        ("jitter_only", 0, 0, 40),
    ]:
        d = (
            500
            + slope * np.arange(6)
            + rng.normal(0, std, (100000, 6))
            + np.diff(rng.normal(0, jitter, (100000, 7)), axis=1)
        )
        m = moment(d)
        se = m.std() / np.sqrt(len(d))
        assert abs(m.mean() - jitter**2) < 5 * se
        out[name] = {
            "expected": jitter**2,
            "observed": float(m.mean()),
            "se": float(se),
        }
    return out


def main():
    out = {"sim": simulations()}
    groups = all_files()
    groups.update(pulse_test=list(pulses("test")), pulse_raven=list(pulses("raven")))
    for key, g in groups.items():
        if key == "others":
            continue
        for clean in (
            [False, True] if key in ("test", "train", "raven", "beyond") else [False]
        ):
            rows = runs(g, 5, clean=clean, people=5)
            if not rows:
                continue
            for clock in (
                ["a"]
                if key.startswith("pulse")
                else ["a", "mid", "b"]
                if key == "named"
                else ["a", "mid", "b", "rise", "peak"]
            ):
                k = key + ("_clean" if clean else "") + "_" + clock
                out[k] = test(rows, clock)
                stats = out[k]["estimates"]
                if clock == "a" or key == "test":
                    print(
                        k,
                        len(rows),
                        np.round(stats["excess"]),
                        np.round(stats["contrast"]),
                        np.round(stats["scaled"], 4),
                    )
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
