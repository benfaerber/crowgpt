"""An independent duration recount from the source with an exact rank-sum null."""

from encounters import HERE, SOURCE  # isort: skip

import csv
import json
import math
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations
from statistics import mean, median


def exact(left, right):
    """All choices within one stratum. Express twice the win count as an integer."""
    numbers = left + right
    # Twice average rank (one-based).
    ranks = [1 + sum(x < y for x in numbers) + sum(x <= y for x in numbers) for y in numbers]
    m = len(left)
    offset = m * (m + 1)
    counts = Counter(sum(v) - offset for v in combinations(ranks, m))
    assert sum(counts.values()) == math.comb(len(numbers), m)
    return counts, sum(ranks[:m]) - offset


def strata(observations):
    grouped = defaultdict(lambda: [[], []])
    for v in observations:
        grouped[v["Year"], v["simpleSocEnv2"]][v["Treatment"] == "sparrowhawk"].append(v["seconds"])
    return {k: v for k, v in grouped.items() if all(v)}


def rate(sets):
    years = defaultdict(list)
    for (year, _), (a, b) in sets.items():
        wins = [float(x > y) + 0.5 * float(x == y) for x in a for y in b]
        years[year].append(mean(wins))
    assert len(years) == 2
    return mean(mean(v) for v in years.values())


def audit():
    (path,) = SOURCE.glob("*.csv")
    with path.open(encoding="cp1252") as f:
        raw = list(csv.DictReader(f))
    obs = [
        dict(r, seconds=Fraction(r["totClearchatdur"]) / int(r["nclearChat"]))
        for r in raw
        if int(r["nclearChat"]) and r["Treatment"] in {"sparrowhawk", "pole-cat", "fox"}
    ]
    sets = strata(obs)
    n = Counter(y for y, _ in sets)
    scale = math.lcm(*(2 * len(n) * n[y] * len(a) * len(b) for (y, _), (a, b) in sets.items()))
    total = 0
    dist = Counter({0: 1})
    for (y, _), (a, b) in sets.items():
        freq, observed = exact(a, b)
        weight = scale // (2 * len(n) * n[y] * len(a) * len(b))
        total += observed * weight
        tmp = Counter()
        for score, count in dist.items():
            for k, p in freq.items():
                tmp[score + k * weight] += p * count
        dist = tmp
    upper = sum(v for k, v in dist.items() if k >= total)
    days = sorted({r["Date"] for r in obs})
    trials = sorted({r["Trial"] for r in obs})
    daily = [rate(strata([v for v in obs if v["Date"] != d])) for d in days]
    single = [rate(strata([v for v in obs if v["Trial"] != t])) for t in trials]
    kept = [rate({k: v for k, v in sets.items() if k != key}) for key in sets]
    medians = {
        t: float(median(v["seconds"] for v in obs if v["TreatCat"] == t))
        for t in {q["TreatCat"] for q in obs}
    }
    return {
        "exact_rate": total / scale,
        "permutations": sum(dist.values()),
        "as_high": upper,
        "p": upper / sum(dist.values()),
        "days": len(days),
        "trials": len(obs),
        "median_seconds": dict(sorted(medians.items())),
        "drop_day": [min(daily), max(daily)],
        "drop_one": [min(single), max(single)],
        "drop_cell": [min(kept), max(kept)],
        "pairs_families": rate(strata([r for r in obs if r["socEnvAnalysis"] == "pairs & families"])),
    }


if __name__ == "__main__":
    out = audit()
    assert math.isclose(
        out["exact_rate"], json.loads((HERE / "results.json").read_text())["length"]["score"]
    )
    (HERE / "audit.json").write_text(json.dumps(out, indent=2) + "\n")
    print(out)
