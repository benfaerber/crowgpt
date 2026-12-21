"""Displaced B within the temporal test half, using the same matching pipeline."""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
from natural import HERE, MAIN, F, data, process, save, shifted


def draw(seed):
    return shifted(ITEMS, np.random.default_rng(seed))


def calculate(half, count=499):
    global ITEMS
    records = data(half)
    out = {}
    with F.Run(f"0211 shifted timing {half}", ["phase"]).stage("phase") as stage:
        for i, sp in enumerate(["all", MAIN]):
            ITEMS = process([r for r in records if sp == "all" or r["species"] == sp])
            real = shifted(ITEMS)
            v = []
            with ProcessPoolExecutor(6) as pool:
                for j, t in enumerate(
                    pool.map(draw, range(211, 211 + count), chunksize=4), 1
                ):
                    v.append(t)
                    if j % 20 == 0 or j == count:
                        stage.update(i * count + j, 2 * count)
            result = {}
            for idx, k in enumerate(
                ["contributors", "continuation", "people", "central", "gain_ms"]
            ):
                value = real[idx]
                n = np.array(v)[:, idx]
                n = n[np.isfinite(n)]
                if not np.isfinite(value) or not len(n):
                    continue
                result[k] = {
                    "real": value,
                    "count": len(n),
                    "range": np.quantile(n, [0.025, 0.5, 0.975]).tolist(),
                    "lower": (1 + int(sum(n <= value))) / (1 + len(n)),
                    "upper": (1 + int(sum(n >= value))) / (1 + len(n)),
                }
            print(
                half,
                sp,
                [
                    (k, round(a["real"], 3), round(a["lower"], 3))
                    for k, a in result.items()
                ],
                flush=True,
            )
            out[sp] = result
    save(HERE / f"shifts{half}.json", out)


if __name__ == "__main__":
    for h in [0, 1]:
        calculate(h)
