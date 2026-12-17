"""A linear score for 'this call gets answered', trained on other birds."""

import os
import sys
from dataclasses import dataclass
from pathlib import Path

os.environ.update(CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
from scipy.optimize import minimize  # noqa: E402

from colony import Fair, Situation  # noqa: E402

REPRESENTATIONS = {"shape": ("shape",), "ear": ("ear",), "both": ("shape", "ear")}
RIDGES = (0.001, 0.01, 0.1)


class Table:
    """Openings with their sound, their place, and the covariates to remove."""

    def __init__(self, openings, sounds):
        assert [o.key for o in openings] == list(sounds["keys"])
        self.openings, self.sounds = np.array(openings, object), sounds
        self.bird = np.array([o.bird for o in openings])
        self.recording = np.array([o.recording.name for o in openings])
        self.colony = np.array([o.recording.colony for o in openings])
        self.stratum = np.array([f"{b}|{r}" for b, r in zip(self.bird, self.recording)])
        self.wait = np.array([o.wait for o in openings])
        self.answered = np.array([o.answered for o in openings])
        recent = np.log1p([o.recent() for o in openings])
        quiet = np.log(np.minimum([o.quiet for o in openings], 60.0))
        notes = np.array([Situation.read(o.label.event) for o in openings])
        self.covariates = np.column_stack([sounds["height"], sounds["floor"], quiet, recent, notes])

    def blocks(self, names, of="call"):
        return [np.asarray(self.sounds[f"{of}_{n}"], float) for n in names]

    def fair(self, rows, answered=None, wait=None):
        answered = self.answered if answered is None else answered
        wait = self.wait if wait is None else wait
        return Fair(self.stratum[rows], wait[rows], answered[rows])


def centred(x, strata):
    _, index = np.unique(strata, return_inverse=True)
    count = np.bincount(index)
    means = np.column_stack([np.bincount(index, c) for c in x.T]) / count[:, None]
    return x - means[index]


@dataclass
class Rule:
    """Pairwise logistic ranking with a ridge, after the covariates are regressed out."""

    representation: str
    ridge: float
    of: str = "call"
    adjust: bool = True

    def _raw(self, table):
        if self.of == "covariates":
            return [table.covariates]
        return table.blocks(REPRESENTATIONS[self.representation], self.of)

    def fit(self, table, rows, fair):
        z = table.covariates[rows]
        self.z_mean, self.z_sd = z.mean(0), z.std(0) + 1e-9
        z = (z - self.z_mean) / self.z_sd
        zc = centred(z, table.stratum[rows])
        self.blocks = []
        for x in self._raw(table):
            x = x[rows]
            slope = np.zeros((z.shape[1], x.shape[1]))
            if self.adjust and self.of != "covariates":
                slope = np.linalg.solve(zc.T @ zc + np.eye(z.shape[1]), zc.T @ centred(x, table.stratum[rows]))
            left = x - z @ slope
            self.blocks.append((slope, left.mean(0), left.std(0) + 1e-9))
        x = self.design(table, rows)
        a, b, weight = fair.winners, fair.losers, fair.weight / len(fair.events)

        def loss(w):
            s = x @ w
            gap = s[a] - s[b]
            pull = -weight / (1 + np.exp(np.clip(gap, -50, 50)))
            slope = np.bincount(a, pull, len(s)) - np.bincount(b, pull, len(s))
            return weight @ np.logaddexp(0, -gap) + self.ridge / 2 * w @ w, x.T @ slope + self.ridge * w

        self.weights = minimize(loss, np.zeros(x.shape[1]), jac=True, method="L-BFGS-B").x
        return self

    def design(self, table, rows):
        z = (table.covariates[rows] - self.z_mean) / self.z_sd
        out = []
        for x, (slope, mean, sd) in zip(self._raw(table), self.blocks):
            out.append((x[rows] - z @ slope - mean) / sd / np.sqrt(x.shape[1]))
        return np.hstack(out)

    def score(self, table, rows):
        return self.design(table, rows) @ self.weights


class LeaveOneBirdOut:
    """Every target bird scored by a rule trained on all the other allowed birds."""

    def __init__(self, table, targets, trainers):
        self.table, self.targets, self.trainers = table, targets, trainers
        self.rows = np.flatnonzero(np.isin(table.bird, targets))

    def scores(self, rule, answered=None, wait=None):
        out = np.full(len(self.table.bird), np.nan)
        for bird in self.targets:
            mine = np.flatnonzero(self.table.bird == bird)
            if not len(mine):
                continue
            others = np.flatnonzero(np.isin(self.table.bird, [b for b in self.trainers if b != bird]))
            rule.fit(self.table, others, self.table.fair(others, answered, wait))
            out[mine] = rule.score(self.table, mine)
        return out[self.rows]

    def fair(self, answered=None, wait=None):
        return self.table.fair(self.rows, answered, wait)


class Verdict:
    """Held-out score with its intervals, its p value and its margin over a control."""

    def __init__(self, test, fair, draws=4000, seed=328):
        self.test, self.fair, self.draws, self.seed = test, fair, draws, seed
        self.bird = test.table.bird[test.rows][fair.events]
        self.recording = test.table.recording[test.rows][fair.events]

    def resampled(self, values, units):
        rng = np.random.default_rng(self.seed)
        names, index = np.unique(units, return_inverse=True)
        total, count = np.bincount(index, values), np.bincount(index)
        pick = rng.integers(0, len(names), (self.draws, len(names)))
        return total[pick].sum(1) / count[pick].sum(1)

    def interval(self, values):
        spans = [np.percentile(self.resampled(values, u), [2.5, 97.5]) for u in (self.bird, self.recording)]
        return max(spans, key=lambda s: s[1] - s[0])

    def margin_floor(self, values):
        return min(np.percentile(self.resampled(values, u), 5) for u in (self.bird, self.recording))

    def p(self, score, draws=2000):
        rng = np.random.default_rng(self.seed)
        seen = self.fair.each(score).mean()
        null = [self.fair.each(self.fair.shuffled(score, rng)).mean() for _ in range(draws)]
        return float((1 + np.sum(np.array(null) >= seen)) / (1 + draws))

    def judge(self, score, control, draws=2000):
        each, other = self.fair.each(score), self.fair.each(control)
        low, high = self.interval(each)
        result = {"score": float(each.mean()), "low": float(low), "high": float(high),
                  "p": self.p(score, draws), "control": float(other.mean()),
                  "margin": float((each - other).mean()), "margin_floor": float(self.margin_floor(each - other)),
                  "answers": len(each), "birds": len(set(self.bird)), "recordings": len(set(self.recording))}
        result["bar"] = [result["score"] >= 0.56, result["low"] > 0.5, result["p"] < 0.05,
                         result["margin_floor"] > 0]
        result["passed"] = all(result["bar"])
        return result
