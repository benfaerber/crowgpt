"""Looked at after results.json was known: how small a hush would have shown, and the same numbers read other ways.

    ... extra.py        writes exploratory.json
"""

import json

import numpy as np
from activity import Contrast, by_person, one_sample
from corpus import HERE, Corpus
from run import Half, SecondQuestion

SHARES = (0.05, 0.1, 0.15, 0.2, 0.3)


class Afterthoughts:
    def __init__(self, half: Half):
        self.half = half
        self.bouts, self.free = half.kept("bout"), half.kept("free")
        self.change = {id(m): half.rules.change(m, half.measure) for m in self.bouts + self.free}

    def people(self, moments: list, values=None) -> dict[str, float]:
        return by_person(moments, [self.change[id(m)] for m in moments] if values is None else values)

    def against_no_change(self) -> dict:
        return one_sample(np.array(list(self.people(self.bouts).values())), np.random.default_rng(0))

    def notes_per_second(self) -> dict:
        out = {}
        for kind, moments in (("bouts", self.bouts), ("call_free", self.free)):
            pairs = [self.half.rules.activity(m, "notes") for m in moments]
            before, after = (by_person(moments, [p[i] for p in pairs]) for i in (0, 1))
            table = np.array([[before[w], after[w]] for w in before])
            pick = np.random.default_rng(0).integers(0, len(table), (10_000, len(table)))
            means = table[pick].mean(1)
            out[kind] = {"before": float(table[:, 0].mean()), "after": float(table[:, 1].mean()),
                         "ratio": float(table[:, 1].mean() / table[:, 0].mean()),
                         "ratio_interval": np.percentile(means[:, 1] / means[:, 0], [2.5, 97.5]).tolist(), "people": len(table)}
        return out

    def power(self, share: float, rounds: int = 200) -> float:
        """How often a full hush after this share of bouts would be found, starting from no average change."""
        values = np.array([self.change[id(m)] for m in self.bouts])
        values = np.where(np.random.default_rng(1).random(len(values)) < 0.5, values, -values)
        free, hits = self.people(self.free), 0
        centre = np.mean(list(free.values()))
        free = {k: v - centre for k, v in free.items()}
        for k in range(rounds):
            rng = np.random.default_rng(k)
            signs = rng.choice([-1, 1], len(values))
            planted = np.where(rng.random(len(values)) < share, -1.0, values * signs)
            planted[~np.isfinite(values)] = np.nan
            people = self.people(self.bouts, planted)
            report = Contrast(people, free, seed=k, draws=1000).report()
            hits += report["interval"][1] < 0
        return hits / rounds

    def by_species(self) -> dict[str, dict]:
        names, groups = self.half.rules.names, {}
        for m in self.bouts:
            best = max(((c, s) for side in self.half.rules.sides(m).values() for w in side for s, c in w["songbirds"].items()))
            groups.setdefault(names.common[best[1]], []).append(m)
        top = sorted(groups.items(), key=lambda g: -len({m.who for m in g[1]}))[:10]
        return {name: {"people": len(self.people(rows)), "change": float(np.mean(list(self.people(rows).values())))}
                for name, rows in top}

    def report(self) -> dict:
        return {"bouts_against_no_change": self.against_no_change(), "notes_per_second": self.notes_per_second(), "by_songbird": self.by_species(),
                "share_of_bouts_fully_hushed_found": {str(s): self.power(s) for s in SHARES}}


def pooled(*reports: dict) -> dict:
    weight = np.array([1 / r["se"] ** 2 for r in reports])
    estimate = float((weight * [r["estimate"] for r in reports]).sum() / weight.sum())
    error = float(weight.sum() ** -0.5)
    return {"estimate": estimate, "interval": [estimate - 1.96 * error, estimate + 1.96 * error]}


def extremes(half: Half) -> dict:
    """The most and the least alarm-like third of bouts."""
    second = SecondQuestion(half)
    score = np.array([t["alarm-like"] for t in second.traits])
    low, high = np.percentile(score, [33.3, 66.7])
    keep = (score <= low) | (score >= high)
    rows = [(m, {**t, "top": float(s >= high)}) for m, t, s, k in zip(second.bouts, second.traits, score, keep) if k]
    return second.slope([m for m, _ in rows], [t for _, t in rows], "top")


def main():
    results, corpus, out = json.loads((HERE / "results.json").read_text()), Corpus(), {}
    for name in ("test", "development"):
        half = Half(name, results["measure"], corpus)
        out[name] = Afterthoughts(half).report() | {"most_against_least_alarm_like_third": extremes(half)}
    out["both_halves_question_1"] = pooled(*(results[h]["question_1"]["primary"] for h in ("test", "development")))
    out["both_halves_songbird_at_0.5"] = pooled(*(results[h]["controls"]["songbird_at_0.5"] for h in ("test", "development")))
    out["both_halves_against_no_change"] = pooled(*(out[h]["bouts_against_no_change"] for h in ("test", "development")))
    (HERE / "exploratory.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
