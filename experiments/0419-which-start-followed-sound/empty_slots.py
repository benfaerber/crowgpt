"""Repeat the silent coin control. Keep the original flip in results.json."""

import itertools
import json

import numpy as np
import which_slot as w

DRAWS = 4096


def one(v, bird, rule, rng, n):
    silent = (~v["sound"]) & (v["age"] >= 2 * w.S) & (v["delay"] >= 100_000)
    times = v["when"][silent]
    g = np.unique(
        np.column_stack([v["day"][silent], times // (1800 * w.S)]), axis=0, return_inverse=True
    )[1]
    t = v["delay"][silent]
    bins = w.ta.codes(t, 14)
    total = np.zeros(n)
    hits = np.zeros((n, 2))
    # With ties split equally the centered comparison is antisymmetric.
    # The cross term x.T A x vanishes, so use x.T A (x+y) instead.
    a = rule[:, bird] - 0.5
    np.testing.assert_allclose(a, -a.swapaxes(-1, -2))
    for j, k in zip(*w.ta.m.l.et.split(g)):
        count = np.bincount(bins[j:k], minlength=14)
        x = rng.binomial(count, 0.5, (n, 14))
        n1 = x.sum(1)
        total += n1 * (k - j - n1) / (k - j)
        hits += x @ (a @ count).T / (k - j)
    return 0.5 + np.divide(hits, total[:, None], out=np.zeros_like(hits), where=total[:, None] > 0)


def main():
    l = w.ta.m.l
    job = l.audit.c.Run("0419 Repeat empty slot labels", ["slots", "flips"])
    with job.stage("slots") as stage:
        ref, _ = l.enroll(l.read())
        data = w.read(stage)
    with job.stage("flips") as stage:
        rule = w.scoring(ref)
        rng = np.random.default_rng(4191)
        ids = sorted({b for b, _ in data.values()})
        by = []
        for i, k in enumerate(ids):
            by.append(np.mean([one(v, b, rule, rng, DRAWS) for b, v in data.values() if b == k], axis=0))
            stage.update(i + 1, len(ids))
        a = np.stack(by)
        delta = a[:, :, 0] - a[:, :, 1]
        signs = np.array(list(itertools.product((-1, 1), repeat=len(ids))))
        est = delta.mean(0)
        p = ((signs @ delta) >= delta.sum(0) - 1e-12).mean(0)
        original = json.loads((w.HERE / "results.json").read_text())["coin"]
        out = {
            "draws": DRAWS,
            "mean": a.mean((0, 1)).tolist(),
            "gain_interval": np.quantile(est, [0.025, 0.975]).tolist(),
            "as_large": int(np.sum(est >= original["gain"]["mean"])),
            "as_small_p": int(np.sum(p <= original["gain"]["p"])),
            "below_05": int(np.sum(p <= 0.05)),
        }
    print(out)
    (w.HERE / "coin.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
