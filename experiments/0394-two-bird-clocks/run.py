"""Calculate all transfer tests with the same fixed limits."""

import json

import bird_trains as bt
from crowgpt.progress import Run


def run():
    progress = Run("0394 Bird clocks", ["on_bird", "rooks"])
    g, files = bt.finch()
    from rooks import load

    result = {}
    with progress.stage("on_bird") as stage:
        result["finch"] = bt.transfer(g, files, bt.np.random.default_rng(394), stage.update)
    with progress.stage("rooks") as stage:
        data, groups = load()
        for i, y in enumerate([2020, 2022]):
            dates = data[y]
            g = groups[y]
            result["AB"[i]] = {
                k: bt.overview(g, bt.real(g, dates, *cfg))
                for k, cfg in (
                    ("main", ()),
                    ("wider", (200000, 4000000, 1)),
                    ("original_scale", (2 * bt.S, 8 * bt.S, 1)),
                )
            }
            stage.update(i + 1, 2)
    return result


if __name__ == "__main__":
    r = run()
    (bt.HERE / "results.json").write_text(json.dumps(r, indent=2, allow_nan=False) + "\n")
    f = r["finch"]
    print(f["balanced"])
    for k, v in f["days"].items():
        print(k, v["all"], v["randomized"]["p"])
    print(f["later_links"], f["first_day_links"])
    for k in "AB":
        print(k, r[k]["main"]["all"], r[k]["wider"]["all"])
