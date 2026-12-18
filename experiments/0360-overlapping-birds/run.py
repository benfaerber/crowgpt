"""Check whether grouped calls and separable changes have the same composition."""

import json

import numpy as np
from choruses import HERE, details, group_graph, paired
from rooks import by_day, load
from voice import network

DRAWS = 99999


def summarize(samples, rng, orders=None):
    n = sum(s.support.sum() for s in samples)
    raw = sum(s.counts.sum((0, 1, 3)) for s in samples) // 2
    m = sum((s.counts * s.mates[None, :, None, :]).sum((0, 1, 3)) for s in samples) // 2
    out = {"birds": int(n), "events": raw.tolist(), "mate_events": m.astype(int).tolist()}
    if n == 0:
        return out
    diff = sum(s.diff[s.support].sum() for s in samples) / n
    out["days_birds"] = int(sum(s.eligible.sum() for s in samples))
    out["matched_participations"] = np.sum(
        [s.raw(s.eligible)["entries"] for s in samples], axis=0
    ).tolist()
    out["shares"] = (sum(s.means[s.support].sum(0) for s in samples) / n).tolist()
    out["diff"] = float(diff)
    for key in ("dates", "units"):
        total, count = np.sum([s.bootstrap(rng, 10000, dates=key == "dates") for s in samples], axis=0)
        out[key] = np.quantile(total[count > 0] / count[count > 0], [0.025, 0.975]).tolist()
    if orders:
        total, count = np.sum([s.shuffled(order) for s, order in zip(samples, orders)], axis=0)
        null = total[count > 0] / count[count > 0]
        p = min(
            1,
            2 * (1 + min((null >= diff - 1e-10).sum(), (null <= diff + 1e-10).sum())) / (1 + len(null)),
        )
        out["p"] = float(p)
        out["null_mean"] = float(null.mean())
    return out


def rates(g, files):
    original = by_day(g, files).sum(0)
    filtered = by_day(
        g, {k: [m for m in v if "pls" not in m.event.lower()] for k, v in files.items()}
    ).sum(0)
    group = group_graph(g, files)
    all_spans = group_graph(g, files, all_spans=True)
    out = {}
    for k, mat in {
        "original": original,
        "remove_tag": filtered,
        "group": group,
        "combined": original + group,
        "all_spans": all_spans,
        "combined_all_spans": original + all_spans,
        "every_pair": original + group_graph(g, files, multiple="every"),
        "one_per_group": original + group_graph(g, files, multiple="split"),
    }.items():
        s = network(g, mat)
        out[k] = {
            "participants": s["calls"],
            "links": round(float(mat[1].sum() / 2), 4),
            "rank": s["rank"][0],
            "first": s["any_sex_first"],
            "unique": s["any_sex_unique"],
            "eligible": s["paired_birds"],
        }
    return out


def main():
    files, groups = load()
    rng = np.random.default_rng(360)
    years = (2020, 2022)
    perms = [groups[y].relabel(rng, DRAWS) for y in years]
    results = {
        "support": {str(y): details(groups[y], files[y]) for y in groups},
        "networks": {str(y): rates(groups[y], files[y]) for y in groups},
    }
    print(results["support"])
    for year, row in results["networks"].items():
        print(year, {k: [round(v["rank"], 4), v["first"]] for k, v in row.items()})
    for mode in (
        "main",
        "clear",
        "thin",
        "include_separable",
        "short",
        "both_short",
        "bare",
        "ignore_case",
        "remove_tag",
    ):
        samples = [paired(groups[y], files[y], mode) for y in years]
        out = {
            str(y): summarize([s], rng, [p] if mode == "main" else None)
            for s, p, y in zip(samples, perms, years)
        }
        pooled = summarize(samples, rng, perms if mode == "main" else None)
        if mode == "main":
            pooled["lead"] = bool(
                pooled["p"] <= 0.05
                and all(out[str(y)]["diff"] * pooled["diff"] > 0 for y in years)
                and all(min(v * pooled["diff"] for v in pooled[k]) > 0 for k in ("dates", "units"))
            )
            print(out)
        print(mode, pooled)
        results[mode] = {**out, "combined": pooled}
    results["later"] = summarize([paired(groups[2021], files[2021])], rng)
    print("later", results["later"])
    (HERE / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
