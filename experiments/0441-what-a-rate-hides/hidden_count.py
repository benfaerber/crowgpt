"""What follows about number of calls from a ratio of calls to exposure?"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0439-raven-audience")]
import audience as au  # isort: skip

import math
from collections import Counter, defaultdict
from itertools import product
from statistics import mean

LIMITS = (1, 2, 5, 10, 20)
FACTORS = (1.0, 1.1, 1.25, 1.5, 2.0, 3.0, 5.0)


def tolerance(rate):
    digits = len(str(rate).split(".")[-1])
    # Up to half a last digit for decimal rates. Require the three short
    # terminating numbers to agree to at least nine decimal places too.
    return 0.5 * 10 ** (-digits if digits >= 8 else -9) + 1e-13


def possible(rate, ticks, limit):
    if rate <= 0 or ticks <= 0:
        raise ValueError("positive rate and time scale required")
    out = []
    for n in range(1, limit + 1):
        t = round(n * ticks / rate)
        if t > 0 and abs(n * ticks / t - rate) <= tolerance(rate):
            out.append(n)
    return out


def overlap(rows):
    high, low, *_ = au.split(rows)
    keys = sorted({x.dyad for x in high} & {x.dyad for x in low})
    return [([x for x in high if x.dyad == k], [y for y in low if y.dyad == k]) for k in keys]


def pair_bounds(h, l):
    """All comparisons share one proposed count for each observed encounter."""
    if not all(h + l):
        return None
    all_high = all_low = all_equal = False
    smallest = math.inf
    largest = -math.inf
    ways = 0
    for v in product(*(h + l)):
        ways += 1
        gaps = [i - j for i, j in product(v[: len(h)], v[len(h) :])]
        all_high |= min(gaps) > 0
        all_low |= max(gaps) < 0
        all_equal |= all(g == 0 for g in gaps)
        credit = mean(au.wc(d) for d in gaps)
        smallest = min(credit, smallest)
        largest = max(credit, largest)
    return {
        "all_more": all_high,
        "all_less": all_low,
        "all_same": all_equal,
        "range": [smallest, largest],
        "ways": ways,
    }


def grid(rows, ticks, limit):
    options = {x.rate: possible(x.rate, ticks, limit) for x in rows}
    paired = overlap(rows)
    results = [
        pair_bounds([options[x.rate] for x in h], [options[x.rate] for x in l]) for h, l in paired
    ]
    valid = [r for r in results if r]
    return {
        "ticks": ticks,
        "limit": limit,
        "fits": sum(bool(options[x.rate]) for x in rows),
        "many": sum(len(options[x.rate]) > 1 for x in rows),
        "pairs": len(valid),
        "more": sum(r["all_more"] for r in valid),
        "less": sum(r["all_less"] for r in valid),
        "same": sum(r["all_same"] for r in valid),
        "possibilities": results,
    }


def duration_guard(x, y, limit):
    """Count ratio is rate ratio times duration ratio in [1 / limit, limit]."""
    if limit < 1:
        raise ValueError("bound must be at least one")
    return 1 if x > limit * y else -1 if y > limit * x else 0


def fractions(rows, match="dyad", size=None):
    h, l, *_ = au.split(rows)
    groups = defaultdict(list)
    for x, y in product(h, l):
        if size is not None and abs(x.size - y.size) > size:
            continue
        key = getattr(x, match) if match else None
        if match and key != getattr(y, match):
            continue
        groups[key].append((x.rate, y.rate))
    table = []
    for limit in FACTORS:
        flags = [[duration_guard(a, b, limit) for a, b in g] for g in groups.values()]
        c = Counter(z for row in flags for z in row)
        table.append(
            {
                "factor": limit,
                "necessarily_more": c[1],
                "necessarily_less": c[-1],
                "unclear": c[0],
                "weighted_more": mean(row.count(1) / len(row) for row in flags),
                "groups_all_more": sum(min(row) == 1 for row in flags),
            }
        )
    return {"groups": len(groups), "n": sum(map(len, groups.values())), "table": table}


def examples(rows):
    # Hypothetical counts apply to each side, so shared attacks get
    # consistent counts even when used in more than one comparison.
    result = []
    for ch, cl in [(1, 1), (1, 2), (2, 1)]:
        obs = []
        for h, l in overlap(rows):
            for a, b in product(h, l):
                d, e = ch / a.rate, cl / b.rate
                assert math.isclose(ch / d, a.rate) and math.isclose(cl / e, b.rate)
                obs.append(round(d / e, 8))
        result.append({"assumed_counts": [ch, cl], "duration_ratios": obs})
    return result


def main(rows):
    assert au.paired(rows)["comparisons"] == au.paired(rows)["wins"] == 8
    return {
        "examples": examples(rows),
        "grid": [grid(rows, t, n) for t in (100, 1000, 10000) for n in LIMITS],
        "same_opponents": fractions(rows),
        "caller": fractions(rows, "victim"),
        "similar_size": fractions(rows, "victim", 2),
        "all": fractions(rows, ""),
    }
