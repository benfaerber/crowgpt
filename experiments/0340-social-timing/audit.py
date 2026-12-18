"""Second implementation from the zipped labels. Exact rather than sampled graph null."""

import csv
import itertools as it
import json
import os
import zipfile
from collections import Counter, defaultdict
from io import TextIOWrapper
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data"))
ZIP = DATA / "research" / "outside-rook-identity-context" / "clean_labels.zip"
# Independent transcription with 2020 membership of the changing group.
MATES = [
    ("Tom", "Elie", "Feisty"),
    ("Kafka", "Pomme", "Brain"),
    ("Merlin", "Jonas"),
    ("Osiris", "Jolene"),
    ("Gigi", "Bashir"),
    ("Cassandra", "Leo"),
    ("Bussell", "Fry"),
]
SCALE = 4 * 420  # two for ties, two for co-mates, lcm of 1..7
METRICS = ("first_second", "seconds_2_to_12", "first_relative_to_later")


def read(year):
    sex = {}
    traces = defaultdict(lambda: defaultdict(list))
    with zipfile.ZipFile(ZIP) as archive:
        for path in archive.namelist():
            if not Path(path).name.startswith(str(year)) or not path.endswith(".tsv"):
                continue
            with archive.open(path) as raw:
                for r in csv.DictReader(TextIOWrapper(raw), delimiter="\t"):
                    if r["Sex"] in ("Male", "Female") and r["Song"] == "FALSE":
                        sex[r["Source"]] = r["Sex"]
                        traces[path][r["Source"]].append(round(float(r["Start"]) * 1e6))
    return sex, traces


def measures(sex, traces):
    """Absolute lag by Cartesian products. Squared first/second scores for exact ranks."""
    n = Counter()
    for file in traces.values():
        n.update({b: len(events) for b, events in file.items()})
    rates, totals = {}, Counter()
    for a, b in it.combinations(sex, 2):
        c = long = 0
        for file in traces.values():
            delta = np.abs(np.subtract.outer(file[a], file[b]))
            c += np.count_nonzero(delta <= 1000000)
            long += np.count_nonzero((delta > 2000000) & (delta <= 12000000))
        den = n[a] * n[b]
        rates[a, b] = rates[b, a] = np.array([c * c / den, long * long / den, (c + 1) / (long + 10)])
        totals["close"] += c
        totals["later"] += long
        if any(a in u and b in u for u in MATES):
            totals["mate_close"] += c
            totals["mate_later"] += long
    return rates, dict(totals, calls=sum(n.values()), files=len(traces))


def points(unit, sex, rates):
    total = np.zeros(3, dtype=np.int64)
    for a, b in it.permutations(unit, 2):
        others = [k for k in sex if k not in unit and sex[k] == sex[b]]
        unit_weight, remainder = divmod(SCALE, 2 * (len(unit) - 1) * len(others))
        assert remainder == 0
        for rival in others:
            result = 1 + np.sign(rates[a, b] - rates[a, rival]).astype(int)
            total += unit_weight * result
    return total


def graphs(sex, rates):
    m = sorted(k for k in sex if sex[k] == "Male")
    f = sorted(k for k in sex if sex[k] == "Female")
    if len(m) == 3:
        # One F-F, one F-M, one unused female and two unused males.
        return np.stack(
            [
                points(ff, sex, rates) + points((b, a), sex, rates)
                for ff in it.combinations(f, 2)
                for a in f
                if a not in ff
                for b in m
            ]
        )
    # Two interchangeable MMF triads, three MF pairs, one unused male and two unused females.
    # Each male allocation takes five distinct females in all possible orders.
    assignments = np.array(list(it.permutations(range(7), 5))).T
    cache = {}
    for size in (1, 2):
        for unit in it.combinations(m, size):
            cache[unit] = np.stack([points((*unit, a), sex, rates) for a in f])
    blocks = []
    for pair1, pair2 in it.combinations(it.combinations(m, 2), 2):
        if set(pair1) & set(pair2):
            continue
        base = cache[pair1][assignments[0]] + cache[pair2][assignments[1]]
        for singles in it.combinations(sorted(set(m) - set(pair1) - set(pair2)), 3):
            block = base.copy()
            for s, indices in zip(singles, assignments[2:]):
                block += cache[s,][indices]
            blocks.append(block)
    return np.vstack(blocks)


def nominate(sex, rates):
    """Top choice against the entire colony without any knowledge of mate sex or status."""
    chosen = {}
    for bird in sex:
        options = sorted((rates[bird, other][0], other) for other in sex if other != bird)
        assert options[-1][0] > options[-2][0]
        chosen[bird] = options[-1][1]
    mutual = [(a, b) for a, b in chosen.items() if chosen[b] == a and a < b]
    paired = {x for u in MATES for x in u if x in sex}

    def mates(a, b):
        return any(a in u and b in u for u in MATES)

    return {
        "n_paired": len(paired),
        "first_mate": sum(mates(a, chosen[a]) for a in paired),
        "n_mutual": len(mutual),
        "true_mutual": sum(mates(a, b) for a, b in mutual),
        "directed_correct": sum(mates(a, chosen[a]) for a in sex),
        "total": len(sex),
    }


def main():
    old = json.loads((HERE / "results.json").read_text())
    report, exact, observed = {}, [], []
    for year, n_graph in [(2020, 2_116_800), (2022, 36)]:
        sex, traces = read(year)
        rates, counts = measures(sex, traces)
        units = [u for u in MATES if u[0] in sex]
        n = sum(map(len, units))
        obs = sum(points(u, sex, rates) for u in units)
        null = graphs(sex, rates)
        assert len(null) == n_graph
        np.testing.assert_allclose(null.mean(0) / (n * SCALE), 0.5)
        vals = obs / (n * SCALE)
        row = old[str(year)]
        np.testing.assert_allclose(vals, [row["score"][k] for k in METRICS], atol=5.1e-8)
        assert counts["calls"] == row["n_calls"]
        assert [counts["mate_close"], counts["mate_later"]] == row["mate_counts"]
        assert [counts["close"], counts["later"]] == row["edge_counts"]
        report[str(year)] = dict(counts, exact_graphs=len(null), **nominate(sex, rates))
        for k, key in enumerate(METRICS):
            report[str(year)][key] = {"score": vals[k], "at_least": int((null[:, k] >= obs[k]).sum())}
        exact.append(null)
        observed.append(obs)
    total = len(exact[0]) * len(exact[1])
    report["pooled"] = {"exact_graphs": total}
    p = []
    for k, key in enumerate(METRICS):
        # Keep integer points throughout, including all ties with the real graph.
        a, b = (arr[:, k] for arr in exact)
        threshold = sum(obs[k] for obs in observed)
        wins = sum(
            int(np.count_nonzero(a >= threshold - value)) * count for value, count in Counter(b).items()
        )
        p.append(wins / total)
        report["pooled"][key] = {
            "score": float(threshold / (16 * SCALE)),
            "at_least": wins,
            "p": wins / total,
        }
    running = 0
    for rank, k in enumerate(np.argsort(p)):
        running = max(running, min(1.0, (3 - rank) * p[k]))
        report["pooled"][METRICS[k]]["holm"] = running
    body = json.dumps(report, indent=2)
    print(body)
    (HERE / "audit.json").write_text(body + "\n")


if __name__ == "__main__":
    main()
