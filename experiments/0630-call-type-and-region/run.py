"""Score the complete grid, or reproduce it without audio from decisions.csv.gz."""

import argparse
import json

import numpy as np

from crowgpt.progress import Run
from grid import N, TOTAL, ledger
from joint import HERE, PIN, PLACES_ALL, TYPES, digest, write
from region_contrasts import DRAWS, Experiment, interval
from votes import TABLE, predict, read_table, write_table

CA = PLACES_ALL.index("California")
NE = PLACES_ALL.index("Northeast")
CAW = TYPES.index("alarm call")


def votes(p):
    return np.where(np.isfinite(p), p >= .5, np.nan)


def target(pred, i):
    return np.where(np.isfinite(pred), pred == i, np.nan)


def coverage(raw, t, r):
    def get(key):
        return raw[key][:, t, r]

    n = get("samples")
    return {
        "requests": len(n), "empty": int((n == 0).sum()), "at_least_1s": int((n >= 24000).sum()),
        "median_seconds": float(np.median(n) / 24000), "isolated": int((get("isolated") > 0).sum()),
        "confident": int((get("crow") >= .5).sum()), "gap": int(np.isfinite(get("gap_crow")).sum()),
        "confident_bouts": int((get("bout_crow") >= .5).sum()),
    }


def by_type(raw, t, paired):
    """Hold type fixed. Each side weights places equally, even with unequal coverage."""
    def col(k):
        return raw[k][None, :, t, :]

    west, gap, other = [votes(col(k)) for k in ("west", "west_gap", "gap_model")]
    ca = paired.rates(target(col("six"), CA))[0]
    places = [r for r in range(len(PLACES_ALL) - 1) if r != CA]
    return {
        "west_east": paired.binary(west),
        "six": paired.six(col("six")),
        "california": {
            "minus_five": interval(ca[:, CA] - ca[:, places].mean(1)),
            "minus_unknown": interval(ca[:, CA] - ca[:, -1]),
            "minus_northeast": interval(ca[:, CA] - ca[:, NE]),
            "votes": {p: interval(ca[:, i]) for i, p in enumerate(PLACES_ALL)},
        },
        "sensitivity": {
            "missing_at_chance": paired.binary(np.nan_to_num(west, nan=.5))["balanced"],
            "confident": paired.binary(np.where(col("crow") >= .5, west, np.nan))["balanced"],
            "at_least_1s": paired.binary(np.where(col("samples") >= 24000, west, np.nan))["balanced"],
            "quiet_with_call_judge": paired.binary(gap)["balanced"],
            "quiet_with_gap_judge": paired.binary(other)["balanced"],
            "call_minus_gap_separation_paired": paired.compare(west, gap),
            "call_minus_gap_model_separation_paired": paired.compare(west, other),
        },
    }


def type_rates(prediction, nclass, weights):
    """Paired rates for every request, per place and across the six named places."""
    wide = prediction.reshape(len(prediction), -1)
    seen = weights @ np.isfinite(wide).astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        rates = np.stack([weights @ (wide == i).astype(float) / seen
                          for i in range(nclass)], axis=2)
    return rates.reshape(len(weights), len(TYPES), len(PLACES_ALL), nclass)


def type_table(proportions, compare):
    """[resample, requested type, vote]. Teacher abstentions stay in denominators."""
    diagonal = np.stack([proportions[:, j, j] for j in range(compare)], axis=1)
    result = {"balanced": interval(diagonal.mean(1)), "targets": {}}
    for j in range(compare):
        other = [k for k in range(compare) if k != j]
        y = proportions[:, :, j]
        result["targets"][TYPES[j]] = {
            "rate": interval(y[:, j]),
            "minus_other_types": interval(y[:, j] - y[:, other].mean(1)),
            "minus_unknown": interval(y[:, j] - y[:, -1]),
        }
    result["shares"] = [[float(x) if np.isfinite(x) else None for x in row] for row in proportions[0]]
    return result


def by_region(prediction, nclass, compare, weights):
    rates = type_rates(prediction, nclass, weights)
    result = {p: type_table(rates[:, :, j], compare) for j, p in enumerate(PLACES_ALL)}
    result["mean_six"] = type_table(rates[:, :, :-1].mean(2), compare)
    return result


def both(raw, weights):
    """Supplementary joint votes per request. Missing isolation counts as a failure."""
    hit = ((raw["six"] == CA) & (raw["human_vote"] == CAW)).astype(float)
    rates = (weights @ hit.reshape(len(hit), -1)).reshape(len(weights), len(TYPES), len(PLACES_ALL))
    asked = rates[:, CAW, CA]
    others = [i for i in range(len(PLACES_ALL) - 1) if i != CA]
    return {
        "hits": int(hit[:, CAW, CA].sum()), "per_request": interval(asked),
        "minus_other_places": interval(asked - rates[:, CAW, others].mean(1)),
        "minus_other_types": interval(asked - rates[:, 1:4, CA].mean(1)),
        "minus_unknown_type": interval(asked - rates[:, -1, CA]),
        "minus_unknown_place": interval(asked - rates[:, CAW, -1]),
        "minus_both_unknown": interval(asked - rates[:, -1, -1]),
    }


def first_long(raw, t, r):
    """Descriptive proxy for the chat worker, independent of all judge scores."""
    long = (raw["samples"][:, t, r] >= 24000).reshape(-1, 4)
    served = long.any(1)
    rows = (np.arange(len(long)) * 4 + long.argmax(1))[served]

    def selected(key):
        return raw[key][rows, t, r]

    place = selected("six") == r if 0 <= r < len(PLACES_ALL) - 1 else None
    call = selected("human_vote") == t if 0 <= t < 4 else None
    return {
        "groups": len(long), "served": len(rows),
        "isolated": int((selected("isolated") > 0).sum()),
        "confident": int((selected("crow") >= .5).sum()),
        "type_hits": int(call.sum()) if call is not None else None,
        "region_hits": int(place.sum()) if place is not None else None,
        "both_hits": int((call & place).sum()) if call is not None and place is not None else None,
    }


def verdict(result, judges, flag):
    def clears(est, bar, lower):
        return bool(est and est[0] >= bar and est[1] > lower)

    key = TYPES[CAW]
    geo = result["region_at_fixed_type"][key]
    calls = result["type_at_fixed_region"]["California"]["targets"][key]
    coverage = result["coverage"]
    checks = {
        "judges": all(judges["judge_pass"].values()),
        "region_coverage": min(cell["isolated"] for cell in coverage[key].values()) >= 50,
        "type_coverage": all(coverage[t]["California"]["empty"] * 10 <= result["per_cell"]
                             for t in TYPES[:4]),
        "west_east": clears(geo["west_east"]["balanced"], .60, .55),
        "six": clears(geo["six"]["balanced"], .25, 1 / 6),
        "california_lift": clears(geo["california"]["minus_five"], .10, 0),
        "caw_lift": clears(calls["minus_other_types"], .10, 0),
        "memorisation": not flag,
    }
    return {"checks": checks, "usable_california_caw": all(checks.values())}


def report(raw, judges, memo, progress=None, draws=DRAWS):
    n = len(raw["id"])
    paired = Experiment([PIN], n, draws)
    result = {
        "per_cell": n, "total": raw["id"].size, "bootstrap_draws": draws,
        "place_order": PLACES_ALL, "type_order": TYPES,
        "coverage": {name: {p: coverage(raw, t, r) for r, p in enumerate(PLACES_ALL)}
                     for t, name in enumerate(TYPES)},
        "region_at_fixed_type": {},
    }
    for i, name in enumerate(TYPES):
        result["region_at_fixed_type"][name] = by_type(raw, i, paired)
        if progress:
            progress(i + 1, len(TYPES) + 2)
    weights = paired.weights[0]
    result["type_at_fixed_region"] = by_region(raw["human_vote"], 4, 4, weights)
    if progress:
        progress(len(TYPES) + 1, len(TYPES) + 2)
    result["teacher_agreement"] = by_region(raw["teacher_vote"], len(TYPES), 5, weights)
    result["supplementary_joint_votes"] = both(raw, weights)
    result["supplementary_first_long"] = {
        t: {p: first_long(raw, i, j) for j, p in enumerate(PLACES_ALL)}
        for i, t in enumerate(TYPES)}
    result.update(verdict(result, judges, memo["flag"]))
    if progress:
        progress(len(TYPES) + 2, len(TYPES) + 2)
    return result


def main(replay):
    run = Run("0630 joint controls", ["decisions", "paired resampling", "verdict"])
    with run.stage("decisions") as stage:
        judges = json.loads((HERE / "judges.json").read_text())
        memo = json.loads((HERE / "memorisation.json").read_text())
        grid = json.loads((HERE / "draws.json").read_text()) if replay else ledger()
        assert memo["split_hash"] == grid["split_hash"] == judges["split_sha256"]
        assert memo["model_hash"] == grid["model_hash"] and memo["generated"] == TOTAL
        assert grid["judge_report_hash"] == digest(HERE / "judges.json")
        assert grid["regions"] == list(PLACES_ALL) and grid["types"] == list(TYPES)
        assert grid["per_cell"] == N and grid["pin"] == PIN
        if not replay:
            write_table(predict(judges))
        raw = read_table()
        stage.say(f"{TOTAL:,} requests, {int((raw['isolated'] > 0).sum()):,} with isolated calls")
    with run.stage("paired resampling") as stage:
        result = report(raw, judges, memo, stage.update)
    with run.stage("verdict") as stage:
        result["inputs"] = {p.name: digest(p) for p in (
            TABLE, HERE / "draws.json", HERE / "memorisation.json", HERE / "judges.json")}
        output = HERE / "results.json"
        if replay:
            assert json.loads(json.dumps(result)) == json.loads(output.read_text())
            print("Replay matches.")
        else:
            write(output, result)
        stage.say(f"Usable California caw control {result['usable_california_caw']}")
        print(result["checks"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", action="store_true", help="verify against archived votes only")
    main(parser.parse_args().replay)
