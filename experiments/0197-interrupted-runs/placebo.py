import numpy as np
from catalog import HERE, F, rows
from turns import compare, groups, sample, save


def tests(tmp):
    x = groups(tmp)
    if not x:
        return None
    s = np.stack(list(x.values()))
    return [(s[:, 0] - s[:, 1]).mean(0)[0], (s[:, 0] - s[:, 1]).mean(0)[4], len(x)]


def run():
    parts = ["main0", "main1", "other0", "other1"]
    repeats = 499
    out = {}
    with F.Run("0197 timing displacement", ["shifts"]).stage("shifts") as stage:
        for i, part in enumerate(parts):
            rng = np.random.default_rng(197)
            d = sample(rows(int(part[-1]), part.startswith("other")))
            real = tests(compare(d))
            null = []
            for j in range(repeats):
                val = tests(compare(d, rng=rng))
                if val is not None:
                    null.append(val)
                if j % 20 == 0 or j + 1 == repeats:
                    stage.update(i * repeats + j + 1, len(parts) * repeats)
            n = np.array(null)
            out[part] = {
                "real": real,
                "repeats": len(n),
                "range": np.quantile(n, [0.025, 0.5, 0.975], axis=0).tolist(),
                "continuation_tail": (1 + sum(n[:, 0] <= real[0])) / (1 + len(n)),
                "wait_tail": (1 + sum(n[:, 1] >= real[1])) / (1 + len(n)),
            }
            print(part, out[part], flush=True)
    save(HERE / "shifts.json", out)


if __name__ == "__main__":
    run()
