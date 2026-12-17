"""`run.py development` to choose settings, `run.py held-out` to score them once."""

import json
import sys

import numpy as np
from calls import NAMES
from catalogue import HERE, OUT, kilometres
from drift import HeadScores, RegionTest, region
from similarity import BINS, Contrast, Judge
from sklearn.decomposition import PCA
from table import Nodes, Table

NEAR, REGION, FAR, OCEAN = (0, 5), (25, 200), (500, 20000), (1000, 20000)
TWINS = 3
COMPONENTS = 20
FEWEST_CALLS = 1
ARCHIVE_PAIRS = {"A": [("A", "A")], "B": [("B", "B")], "across": [("A", "B")]}


class Whitener:
    """Principal directions learned on development people."""

    def __init__(self, vectors):
        have = ~np.isnan(vectors).any(1)
        self.pca = PCA(COMPONENTS, whiten=True, random_state=0).fit(self._unit(vectors[have]))

    @staticmethod
    def _unit(vectors):
        return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)

    def __call__(self, vectors):
        out = np.full((len(vectors), COMPONENTS), np.nan)
        have = ~np.isnan(vectors).any(1)
        out[have] = self.pca.transform(self._unit(vectors[have]))
        return out


class Study:
    def __init__(self, half):
        self.half = half
        self.table = Table(half, FEWEST_CALLS)
        self.nodes = Nodes(self.table)
        self.raw = self.table.standardise(self.table.measures())
        self.clean = self.table.without_conditions(self.raw)
        self.twins = [
            self.table.without_conditions(self.table.standardise(self.table.borrowed(n)))
            for n in range(TWINS)
        ]
        self.main = Contrast(self.nodes, NEAR, FAR)
        self.judge = Judge(self.main)

    def primary(self):
        own = self.main.per_anchor(self.nodes.average(self.clean))
        lent = np.mean([self.main.per_anchor(self.nodes.average(t)) for t in self.twins], 0)
        out = {
            "counts": self.table.counts | {"nodes": len(self.nodes)},
            "calls": self.judge.verdict(self.nodes.average(self.clean)),
            "borrowed": self.judge.interval(lent.mean(1)),
            "calls_minus_borrowed": self.judge.interval((own - lent).mean(1)),
            "each_measure": {
                name: self.judge.interval(own[:, k]) for k, name in enumerate(NAMES)
            },
            "each_measure_borrowed": {
                name: self.judge.interval(lent[:, k]) for k, name in enumerate(NAMES)
            },
            "conditions_left_in": self.judge.verdict(self.nodes.average(self.raw)),
        }
        for name, archives in ARCHIVE_PAIRS.items():
            contrast = Contrast(self.nodes, NEAR, FAR, archives=archives)
            out[f"archive_{name}"] = Judge(contrast).verdict(self.nodes.average(self.clean))
        out["passes"] = self._passes(out)
        return out

    @staticmethod
    def _passes(out):
        calls = out["calls"]
        return {
            "large_enough": calls["estimate"] >= 0.03
            and calls["low"] > 0
            and calls["shuffled_p"] < 0.05,
            "beyond_borrowed": out["calls_minus_borrowed"]["low"] > 0,
            "both_archives": min(out[f"archive_{a}"]["estimate"] for a in "AB") > 0,
        }

    def distances(self):
        values = self.nodes.average(self.clean)
        out = {}
        for name, span in BINS.items():
            contrast = Contrast(self.nodes, span, FAR)
            per = contrast.per_anchor(values, side=1).mean(1)
            out[name] = {
                "anchors": len(per),
                "person_pairs": contrast.person_pairs,
                **Judge(contrast).interval(per),
            }
        return out

    def scales(self):
        values = self.nodes.average(self.clean)
        return {
            "S1_neighbours_beyond_region": Judge(
                Contrast(self.nodes, NEAR, REGION)
            ).verdict(values),
            "S2_region_beyond_continent": Judge(
                Contrast(self.nodes, REGION, OCEAN)
            ).verdict(values),
        }

    def robustness(self):
        values = self.nodes.average(self.clean)
        coast = (self.nodes.lng < -121) & (self.nodes.lat >= 42)
        return {
            "leaving_out_pairs_under_1_km": Judge(Contrast(self.nodes, (1, 5), FAR)).verdict(
                values
            ),
            "leaving_out_pacific_northwest": Judge(
                Contrast(self.nodes, NEAR, FAR, keep=~coast)
            ).verdict(values),
            "same_person_same_place_other_days": self.yardstick(),
        }

    def yardstick(self, apart=14):
        """How alike one person's recordings of one place are on different days."""
        t, values = self.table, np.nan_to_num(self.table.standardise(self.clean))
        rng, scores, blocks = np.random.default_rng(7), [], []
        for person in np.unique(t.person):
            mine = np.flatnonzero(t.person == person)
            if len(mine) < 2:
                continue
            a, b = np.triu_indices(len(mine), 1)
            a, b = mine[a], mine[b]
            turns = np.abs(t.quarter[a] - t.quarter[b])
            good = (
                (np.abs(t.day[a] - t.day[b]) > apart)
                & (np.minimum(turns, 4 - turns) <= 1)
                & (kilometres(t.lat[a], t.lng[a], t.lat[b], t.lng[b]) < 2)
                & (t.archive[a] == t.archive[b])
            )
            a, b = a[good], b[good]
            if not len(a):
                continue
            pick = rng.permutation(len(a))[:200]
            scores.append((values[a[pick]] * values[b[pick]]).mean())
            blocks.append(t.block[mine[0]])
        holder = type("People", (), {"block": np.array(blocks)})
        return {"people": len(scores), **Judge(holder).interval(np.array(scores))}

    def embeddings(self, development):
        out, per = {}, {}
        own_whitener = Whitener(development.vectors("calls"))
        gap_whitener = Whitener(development.vectors("gaps"))
        gaps = gap_whitener(self.table.vectors("gaps"))
        views = {
            "calls": own_whitener(self.table.vectors("calls")),
            "gaps": gaps,
            "borrowed": own_whitener(self.table.vectors("borrowed")),
        }
        filled = np.nan_to_num(gaps)
        views["calls_without_conditions_and_gaps"] = self.table.without_conditions(
            views["calls"], filled
        )
        views["borrowed_without_conditions_and_gaps"] = self.table.without_conditions(
            views["borrowed"], filled
        )
        for name, values in views.items():
            averaged = self.nodes.average(values)
            per[name] = self.main.per_anchor(averaged).mean(1)
            out[name] = self.judge.interval(per[name]) | self.judge.shuffled_p(averaged)
        out["S3_calls_minus_gaps"] = self.judge.interval(per["calls"] - per["gaps"])
        out["calls_minus_borrowed"] = self.judge.interval(per["calls"] - per["borrowed"])
        out["adjusted_calls_minus_borrowed"] = self.judge.interval(
            per["calls_without_conditions_and_gaps"]
            - per["borrowed_without_conditions_and_gaps"]
        )
        return out

    def drift(self):
        t = self.table
        ids = [r.id for r in t.rows]
        scores = HeadScores(ids)
        regions = np.array([region(a, b) for a, b in zip(t.lat, t.lng)])
        out = {}
        for kind in ("crow", "empty"):
            raw = scores.matrix(ids, kind)
            clean = t.without_conditions(t.standardise(raw))
            out[kind] = {
                name: RegionTest(clean[:, k], t.person, regions).result()
                for k, name in enumerate(scores.classes)
            }
        raw = scores.matrix(ids, "crow")
        chance = 1 / (1 + np.exp(-raw))
        out["share_over_half"] = {
            name: {
                str(r): round(float(np.nanmean(chance[regions == r, k] > 0.5)), 3)
                for r in np.unique(regions)
            }
            for k, name in enumerate(scores.classes)
        }
        return out

    def planted(self, shares=(0.0, 0.03, 0.05, 0.1), rounds=100):
        """Shuffled people given a made-up local accent of known size."""
        n, orders = self.nodes, self.judge.orders()
        rng = np.random.default_rng(11)
        values = self.nodes.average(self.clean)
        _, cell = np.unique(
            np.stack([np.round(n.lat / 0.1), np.round(n.lng / 0.1)]), axis=1, return_inverse=True
        )
        cell = cell.ravel()
        out = {}
        for share in shares:
            found = []
            for _ in range(rounds):
                accent = rng.normal(size=(cell.max() + 1, values.shape[1]))[cell]
                mixed = np.sqrt(1 - share) * values[next(orders)] + np.sqrt(share) * accent
                found.append(self.judge.interval(self.main.per_anchor(mixed).mean(1)))
            estimates = np.array([f["estimate"] for f in found])
            hit = [f["estimate"] >= 0.03 and f["low"] > 0 for f in found]
            out[str(share)] = {
                "mean_estimate": round(float(estimates.mean()), 4),
                "sd": round(float(estimates.std()), 4),
                "passes_first_condition": round(float(np.mean(hit)), 3),
            }
        return out


def holm(tests):
    ranked, worst, out = sorted(tests.items(), key=lambda kv: kv[1]), 0.0, {}
    for i, (name, p) in enumerate(ranked):
        worst = max(worst, min(1.0, p * (len(ranked) - i)))
        out[name] = round(worst, 5)
    return out


def main(half):
    study = Study(half)
    development = study.table if half == "development" else Table("development", FEWEST_CALLS)
    results = {"half": half, "primary": study.primary()}
    print(json.dumps(results["primary"], indent=1), flush=True)
    results["distances"] = study.distances()
    results["scales"] = study.scales()
    results["robustness"] = study.robustness()
    results["embeddings"] = study.embeddings(development)
    results["drift"] = study.drift()
    results["planted_accent"] = study.planted()
    strongest = min(v["p"] for v in results["drift"]["crow"].values())
    results["holm"] = holm(
        {
            "S1": results["scales"]["S1_neighbours_beyond_region"]["shuffled_p"],
            "S2": results["scales"]["S2_region_beyond_continent"]["shuffled_p"],
            "S3": results["embeddings"]["S3_calls_minus_gaps"]["bootstrap_p"],
            "S4": min(1.0, strongest * len(results["drift"]["crow"])),
        }
    )
    target = HERE / "results.json" if half == "held-out" else OUT / "development.json"
    target.write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps({k: v for k, v in results.items() if k != "primary"}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
