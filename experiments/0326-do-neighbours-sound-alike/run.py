"""`run.py development` to choose settings, `run.py held-out` to score them once."""

import json
import sys

import numpy as np
from calls import NAMES
from catalogue import HERE, OUT, kilometres
from drift import HeadScores, RegionTest, region
from extract import Detections
from similarity import BINS, Contrast, Judge
from sklearn.decomposition import PCA
from table import Nodes, Table

NEAR, REGION, FAR, OCEAN = (0, 5), (25, 200), (500, 20000), (1000, 20000)
TWINS = 3
PITCH = NAMES.index("pitch")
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
    def __init__(self, half, fewest_calls=FEWEST_CALLS):
        self.half = half
        self.table = Table(half, fewest_calls)
        self.nodes = Nodes(self.table)
        self.raw = self.table.standardise(self.table.measures())
        self.clean = self.table.without_conditions(self.raw)
        self.twins = [
            self.table.without_conditions(self.table.standardise(self.table.borrowed(n)))
            for n in range(TWINS)
        ]
        self.main = Contrast(self.nodes, NEAR, FAR)
        self.judge = Judge(self.main)

    def judge_calls(self):
        return self.judge.verdict(self.nodes.average(self.clean))

    def primary(self):
        out = {
            "counts": self.table.counts | {"nodes": len(self.nodes)},
            **self.against_borrowed(self.main),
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

    def against_borrowed(self, contrast, wide=False):
        """One contrast for the calls, for borrowed calls, and their difference."""
        judge = Judge(contrast, wide)
        own = contrast.per_anchor(self.nodes.average(self.clean))
        lent = np.mean([contrast.per_anchor(self.nodes.average(t)) for t in self.twins], 0)
        return {
            "calls": judge.verdict(self.nodes.average(self.clean)),
            "borrowed": judge.interval(lent.mean(1)),
            "calls_minus_borrowed": judge.interval((own - lent).mean(1)),
            "each_measure": {n: judge.interval(own[:, k]) for k, n in enumerate(NAMES)},
            "each_measure_borrowed": {
                n: judge.interval(lent[:, k]) for k, n in enumerate(NAMES)
            },
        }

    def distances(self):
        values = self.nodes.average(self.clean)
        out = {}
        for name, span in BINS.items():
            contrast = Contrast(self.nodes, span, FAR)
            judge = Judge(contrast, wide=span[0] >= 25)
            per = contrast.per_anchor(values, side=1).mean(1)
            lent = np.mean(
                [contrast.per_anchor(self.nodes.average(t), side=1) for t in self.twins], 0
            )
            out[name] = {
                "anchors": len(per),
                "person_pairs": contrast.person_pairs,
                **judge.interval(per),
                "borrowed": judge.interval(lent.mean(1)),
            }
        return out

    def scales(self):
        near = Contrast(self.nodes, NEAR, REGION)
        return {
            "S1_neighbours_beyond_region": Judge(near).verdict(self.nodes.average(self.clean)),
            "S2_region_beyond_continent": self.against_borrowed(
                Contrast(self.nodes, REGION, OCEAN), wide=True
            ),
            "S2_checks": self.region_checks(),
        }

    def region_checks(self):
        """The regional contrast again with one explanation removed at a time."""
        values, n = self.nodes.average(self.clean), self.nodes
        coast = (n.lng < -121) & (n.lat >= 42)
        variants = {
            "archive_A": {"archives": ARCHIVE_PAIRS["A"]},
            "archive_B": {"archives": ARCHIVE_PAIRS["B"]},
            "archives_across": {"archives": ARCHIVE_PAIRS["across"]},
            "without_pacific_northwest": {"keep": ~coast},
            "september_to_february": {"keep": np.isin(n.quarter, (0, 3))},
            "march_to_august": {"keep": np.isin(n.quarter, (1, 2))},
            "west_of_102": {"keep": n.lng < -102},
            "east_of_102": {"keep": n.lng >= -102},
            "surely_american_crow": {"keep": self._nodes_where(self.table.crow_scores() >= 0.5)},
            "plain_calls_only": {"keep": self._nodes_where(self._plain())},
        }
        out = {}
        for name, options in variants.items():
            contrast = Contrast(n, REGION, OCEAN, **options)
            if len(contrast.anchors) >= 20:
                out[name] = Judge(contrast, wide=True).verdict(values)
        return out

    def _plain(self):
        detections = Detections()
        return np.array([detections.mostly_plain(r.id) for r in self.table.rows])

    def _nodes_where(self, recordings):
        return np.array([recordings[m].all() for m in self.nodes.members])

    def pitch_map(self, development):
        """Pitch predicted from development people's pitch around each place."""
        out = {}
        guide = development.nodes.average(development.clean)[:, PITCH]
        guess = self._smooth(development.nodes, guide)
        for name, values in {"calls": [self.clean], "borrowed": self.twins}.items():
            found = [self._map_score(guess, self.nodes.average(v)[:, PITCH]) for v in values]
            out[name] = {
                "correlation": round(float(np.mean([f[0] for f in found])), 4),
                "low": round(float(np.mean([f[1] for f in found])), 4),
                "high": round(float(np.mean([f[2] for f in found])), 4),
                "shuffled_p": found[0][3] if len(found) == 1 else None,
            }
        return out

    def _smooth(self, source, values, width=300):
        n = self.nodes
        out = np.empty(len(n))
        for i in range(len(n)):
            away = kilometres(n.lat[i], n.lng[i], source.lat, source.lng)
            w = np.exp(-0.5 * (away / width) ** 2) + 1e-12
            out[i] = np.sum(w * values) / w.sum()
        return out

    def _map_score(self, guess, pitch, draws=2000):
        people, code = np.unique(self.nodes.person, return_inverse=True)
        size = np.bincount(code)
        x, y = np.bincount(code, guess) / size, np.bincount(code, pitch) / size
        block = np.array([Contrast._widen(b) for b in self.nodes.block])
        _, cell = np.unique(block, return_inverse=True)
        cell = cell[np.unique(code, return_index=True)[1]]
        rng = np.random.default_rng(13)
        real = np.corrcoef(x, y)[0, 1]
        members = [np.flatnonzero(cell == c) for c in range(cell.max() + 1)]
        boot = []
        for _ in range(draws):
            take = np.concatenate([members[c] for c in rng.integers(0, len(members), len(members))])
            boot.append(np.corrcoef(x[take], y[take])[0, 1])
        null = [np.corrcoef(x, rng.permutation(y))[0, 1] for _ in range(draws)]
        low, high = np.percentile(boot, [2.5, 97.5])
        return real, low, high, round(float((1 + np.sum(np.array(null) >= real)) / (1 + draws)), 5)

    def pitch_by_region(self):
        """Semitones against A440 after conditions are removed, by region."""
        t, pitch = self.table, self.table.measures()[:, PITCH]
        clean = t.without_conditions(pitch[:, None])[:, 0] + np.nanmean(pitch)
        regions = np.array([region(a, b) for a, b in zip(t.lat, t.lng)])
        out = {}
        for name in np.unique(regions):
            mine = (regions == name) & ~np.isnan(clean)
            people = np.unique(t.person[mine])
            means = np.array([clean[mine & (t.person == p)].mean() for p in people])
            middle, error = means.mean(), means.std() / np.sqrt(len(means))
            out[str(name)] = {
                "people": len(people),
                "hz": round(float(440 * 2 ** (middle / 12)), 1),
                "semitones": round(float(middle), 3),
                "standard_error": round(float(error), 3),
                "spread_between_people": round(float(means.std()), 3),
            }
        return out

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
            "at_least_three_calls": Study(self.half, 3).judge_calls(),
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
        out["by_scale"] = self._embedding_scales(views)
        return out

    def _embedding_scales(self, views):
        """The adjusted embedding view at every distance the measures are tested at."""
        own, lent = (
            self.nodes.average(views[f"{kind}_without_conditions_and_gaps"])
            for kind in ("calls", "borrowed")
        )
        spans = {
            "neighbours_beyond_region": (NEAR, REGION),
            "pairs_1_to_5_km": ((1, 5), FAR),
            "region_beyond_continent": (REGION, OCEAN),
        }
        out = {}
        for name, (near, far) in spans.items():
            contrast = Contrast(self.nodes, near, far)
            judge = Judge(contrast, wide=near == REGION)
            out[name] = {"calls": judge.verdict(own), "borrowed": judge.verdict(lent)}
        for name, span in BINS.items():
            contrast = Contrast(self.nodes, span, FAR)
            judge = Judge(contrast, wide=span[0] >= 25)
            out[f"{name} km"] = {
                kind: judge.interval(contrast.per_anchor(v, side=1).mean(1))
                for kind, v in (("calls", own), ("borrowed", lent))
            }
        return out

    def drift(self):
        t = self.table
        ids = [r.id for r in t.rows]
        scores = HeadScores(ids)
        regions = np.array([region(a, b) for a, b in zip(t.lat, t.lng)])
        out = {}
        crow, empty = (t.standardise(scores.matrix(ids, k)) for k in ("crow", "empty"))
        background = np.nan_to_num(empty)
        sound = np.hstack([background, np.nan_to_num(self.raw)])
        views = {
            "crow": t.without_conditions(crow),
            "empty": t.without_conditions(empty),
            "crow_beyond_empty": t.without_conditions(crow, background),
            "crow_beyond_empty_and_measures": t.without_conditions(crow, sound),
        }
        for kind, clean in views.items():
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
    development = study if half == "development" else Study("development")
    results = {"half": half, "primary": study.primary()}
    print(json.dumps(results["primary"], indent=1), flush=True)
    results["distances"] = study.distances()
    results["scales"] = study.scales()
    results["robustness"] = study.robustness()
    results["embeddings"] = study.embeddings(development.table)
    results["pitch_map"] = study.pitch_map(development)
    results["pitch_by_region"] = study.pitch_by_region()
    results["drift"] = study.drift()
    results["planted_accent"] = study.planted()
    strongest = min(v["p"] for v in results["drift"]["crow"].values())
    results["holm"] = holm(
        {
            "S1": results["scales"]["S1_neighbours_beyond_region"]["shuffled_p"],
            "S2": results["scales"]["S2_region_beyond_continent"]["calls"]["shuffled_p"],
            "S3": results["embeddings"]["S3_calls_minus_gaps"]["bootstrap_p"],
            "S5": results["pitch_map"]["calls"]["shuffled_p"],
            "S4": min(1.0, strongest * len(results["drift"]["crow"])),
        }
    )
    target = HERE / "results.json" if half == "held-out" else OUT / "development.json"
    target.write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps({k: v for k, v in results.items() if k != "primary"}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
