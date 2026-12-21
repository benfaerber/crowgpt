"""Shift entire streams independently in each file, preserving run rhythms."""

import numpy as np
from beat import HERE, F, contributor_means, prep, rows, sample, save


def stats(g):
    cmp = contributor_means(g)
    a = contributor_means(g, False)
    if len(cmp):
        return np.r_[len(cmp), np.mean(cmp[:, 1] - cmp[:, 0]), a[:, 1:].mean(0)]


def main():
    out = {}
    parts = ["main0", "main1", "other0", "other1"]
    count = 999
    with F.Run("0204 displaced rhythms", ["shifts"]).stage("shifts") as stage:
        for i, part in enumerate(parts):
            rng = np.random.default_rng(204 + i)
            d = prep(rows(int(part[-1]), part.startswith("other")))
            real = stats(sample(d))
            null = []
            for j in range(count):
                v = stats(sample(d, rng=rng))
                if v is not None:
                    null.append(v)
                if j % 25 == 0 or j + 1 == count:
                    stage.update(i * count + j + 1, count * len(parts))
            n = np.array(null)
            out[part] = {
                "repeats": len(n),
                "keys": ["people", "gap_gain_ms", "central", "three_rate"],
                "real": real.tolist(),
                "range": np.quantile(n, [0.025, 0.5, 0.975], axis=0).tolist(),
                "tail": ((1 + (n >= real).sum(0)) / (1 + len(n))).tolist(),
            }
            print(
                part,
                real.round(3),
                np.median(n, axis=0).round(3),
                out[part]["tail"],
                flush=True,
            )
    save(HERE / "shifts.json", out)


if __name__ == "__main__":
    main()
