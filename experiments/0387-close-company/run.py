"""Separate confusable voices, close starts and habitat sharing at other scales."""

from voice_clocks import HERE, COUNT, TIMES, matrices, normalize, np  # isort: skip
import json

from crowgpt.progress import Run
from graphs import concordance, first
from rooks import load, score
from twotimes import YEARS, args

KEYS = (*TIMES, *("adjust_" + k for k in TIMES[1:]))


def difference(values, controls=True):
    rival = np.maximum(values[..., 0], values[..., 2]) if controls else values[..., 2]
    return values[..., 1] - rival


def interval(x):
    return np.quantile(x, [0.025, 0.975], method="inverted_cdf").tolist()


def ranks(g, tab):
    return score(g, tab), first(g, tab)


def draw(g, counts, all_days):
    seq = []
    for a in range(0, len(counts), 200):
        w = counts[a : a + 200]
        b = (w @ all_days.reshape(len(all_days), -1)).reshape(len(w), *all_days.shape[1:])
        seq.append(score(g, normalize(b)))
    return np.vstack(seq)


def combine(days, g, rng):
    n = len(days["marked"])
    samples = rng.multinomial(n, np.ones(n) / n, COUNT)
    ref = normalize(days["marked"].sum(0))[1]
    reports = {}
    boot = {}
    for name, arr in days.items():
        matrix = normalize(arr.sum(0))
        value, hits = ranks(g, matrix)
        valid = name in ("heard", "peaks")
        base = matrix[1]
        report = {}
        for k, key in enumerate(KEYS):
            if k == 0 and not valid:
                continue
            report[key] = {
                "rank": float(value[k]),
                "first": int(hits[k]),
                "vs_marked": concordance(ref, matrix[k])[0],
                "vs_short": concordance(base, matrix[k])[0],
            }
        reports[name] = report
        if name in ("marked", "heard", "peaks"):
            boot[name] = draw(g, samples, arr)
            report["contrast"] = float(difference(value, valid))
            report["ci"] = interval(difference(boot[name], valid))
    return reports, boot


def pool(part, sizes, draws):
    out = {}
    for name in part[0]:
        reports = [a[name] for a in part]
        result = {}
        for key in KEYS:
            if key not in reports[0]:
                continue
            result[key] = {
                "rank": float(np.average([r[key]["rank"] for r in reports], weights=sizes)),
                "first": sum(r[key]["first"] for r in reports),
            }
        if name in draws[0]:
            score = np.average([b[name] for b in draws], axis=0, weights=sizes)
            result["contrast"] = result["short"]["rank"] - max(
                result[k]["rank"] for k in (("seconds",) if name == "marked" else ("seconds", "sound"))
            )
            result["ci"] = interval(difference(score, name != "marked"))
            if name == "heard":
                result["passes"] = (
                    result["contrast"] >= 0.05
                    and result["ci"][0] > 0
                    and all(r["contrast"] > 0 for r in reports)
                )
        out[name] = result
    return out


def run(batch):
    files, groups = load()
    length = batch.lengths()
    progress = Run("0387 Clocks " + batch.dest.name, ["A", "B"])
    rng = np.random.default_rng(387)
    scores, draws, sizes = [], [], []
    out = {}
    for y, key in zip(YEARS, ("A", "B"), strict=True):
        with progress.stage(key) as stage:
            g = groups[y]
            days, counts = matrices(batch, y, g, files[y], length, stage.update)
            table, boot = combine(days, g, rng)
            stage.update(1, 1)
            scores.append(table)
            draws.append(boot)
            sizes.append(len(g.partners))
            out[key] = {"dates": len(days["heard"]), "records": counts, **table}
    out["pooled"] = pool(scores, sizes, draws)
    return out


if __name__ == "__main__":
    batch = args()
    result = run(batch)
    path = HERE / ("results.json" if batch.dev else "additional.json")
    path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    for k, d in result.items():
        print(k)
        for v in ("marked", "heard", "peaks", "heard_best", "peaks_best"):
            print(
                v,
                " ".join(
                    f"{key}:{100 * d[v][key]['rank']:.1f}/{d[v][key]['first']}"
                    for key in TIMES
                    if key in d[v]
                ),
                d[v].get("ci"),
            )
