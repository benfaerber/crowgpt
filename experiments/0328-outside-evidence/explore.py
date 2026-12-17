"""Looks taken after the held-out score. None of this was planned.

  nice -n 10 pipelines/representation/.venv-birdnet/bin/python -I \
      experiments/0328-outside-evidence/explore.py
"""

import json
import os
import sys
from pathlib import Path

os.environ.update(CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

from choose import CHOSEN, load  # noqa: E402
from colony import CHORUS, HERE, Situation  # noqa: E402
from exchanges import LATER, Answers, Birds, Openers, calls_within  # noqa: E402
from rehearse import PROPERTIES, Planted  # noqa: E402
from rule import Rule, Verdict, centred  # noqa: E402
from sounds import Shape  # noqa: E402

COVARIATES = ["loudness", "background", "time_since_last_sound", "others_last_minute",
              "own_last_minute", "song_last_minute", *Situation.NAMES]


class OwnVoice:
    """Each recording scored by a rule trained on the same bird's other recordings."""

    def __init__(self, table):
        self.table, self.rows = table, np.arange(len(table.bird))

    def scores(self, rule, answered=None, wait=None):
        out = np.zeros(len(self.rows))
        for stratum in np.unique(self.table.stratum):
            mine = np.flatnonzero(self.table.stratum == stratum)
            bird, recording = stratum.split("|")
            others = np.flatnonzero((self.table.bird == bird) & (self.table.recording != recording))
            fair = self.table.fair(others, answered, wait) if len(others) else None
            if fair is not None and len(fair.events) >= 5:
                out[mine] = rule.fit(self.table, others, fair).score(self.table, mine)
            else:
                out[mine] = np.nan
        return out

    def judge(self, answered=None, wait=None, draws=2000):
        recipe = json.loads(CHOSEN.read_text())["chosen"]
        call, before = (self.scores(Rule(recipe["representation"], recipe["ridge"], of), answered, wait)
                        for of in ("call", "before"))
        keep = np.isfinite(call)
        answered = (self.table.answered if answered is None else answered) & keep
        wait = np.where(keep, self.table.wait if wait is None else wait, -1.0)
        fair = self.table.fair(self.rows, answered, wait)
        result = Verdict(self, fair).judge(np.nan_to_num(call), np.nan_to_num(before), draws)
        return {k: result[k] for k in ("score", "low", "high", "p", "control", "answers", "birds")}

    def planted(self, strength, repeats=60):
        planted, found = Planted(self.table), []
        for seed in range(repeats):
            rng = np.random.default_rng([3280, int(strength * 100), seed])
            answered, wait, _ = planted.deal(PROPERTIES[seed % len(PROPERTIES)], strength, rng)
            found.append(self.judge(answered, wait, draws=200))
        return {"strength": strength, "mean_score": float(np.mean([f["score"] for f in found])),
                "found": float(np.mean([f["p"] < 0.05 and f["low"] > 0.5 for f in found]))}


class OneAtATime:
    """Every single quantity as its own score, over all birds, with a family-wise p."""

    def __init__(self, table):
        self.table = table
        self.fair = table.fair(np.arange(len(table.bird)))
        self.rows = np.arange(len(table.bird))

    def each(self, x):
        return np.array([self.fair.each(c).mean() for c in x.T])

    def table_of(self, x, names, draws=1000):
        verdict = Verdict(self, self.fair)
        rng, seen = np.random.default_rng(328), self.each(x)
        order = np.arange(len(x)).astype(float)
        worst = [np.abs(self.each(x[self.fair.shuffled(order, rng).astype(int)]) - 0.5).max() for _ in range(draws)]
        out = []
        for name, column, score in zip(names, x.T, seen):
            low, high = verdict.interval(self.fair.each(column))
            out.append({"name": name, "score": float(score), "low": float(low), "high": float(high),
                        "family_p": float((1 + np.sum(np.array(worst) >= abs(score - 0.5) - 1e-12)) / (1 + draws))})
        return sorted(out, key=lambda r: -abs(r["score"] - 0.5))


class Delay:
    """How soon the answer comes, for a named bird and for a chorus, against quiet gaps."""

    EDGES = np.round(np.arange(0, 2.01, 0.1), 1)

    def __init__(self, colony):
        self.colony = colony

    def curve(self):
        named, chorus, quiet = (np.zeros(len(self.EDGES) - 1) for _ in range(3))
        n = 0
        for o, own, others in Answers(self.colony).pairs():
            n += 1
            if own is not None:
                (chorus if o.next.who == CHORUS else named)[:] += np.histogram([own], self.EDGES)[0]
            quiet += np.histogram([x for x in others if x is not None], self.EDGES)[0] / len(others)
        return [{"from": float(a), "named": float(x / n), "chorus": float(c / n), "quiet": float(q / n)}
                for a, x, c, q in zip(self.EDGES[:-1], named, chorus, quiet)]

    def without(self, drop):
        values = {}
        for o, own, others in Answers(self.colony).pairs():
            if not drop(o):
                values.setdefault(o.bird, []).append(
                    float(own is not None and own <= 2) - np.mean([x is not None and x <= 2 for x in others]))
        summary = Birds(values, self.colony.colony_of).summary()
        return {k: summary[k] for k in ("estimate", "low", "high", "p", "birds", "cases", "above")}


class Return:
    """The two chances behind S2."""

    @staticmethod
    def rates(colony):
        own, base = [], []
        for group in Openers(colony).strata.values():
            for o in group:
                if o.answered and o.next.named and o.label.end + o.wait + LATER <= o.recording.seconds:
                    rivals = [x for x in group if x is not o and x.wait > o.wait
                              and x.label.end + o.wait + LATER <= x.recording.seconds]
                    if rivals:
                        own.append(calls_within(o.recording, o.bird, o.label.end + o.wait, LATER, False))
                        base.append(np.mean([calls_within(x.recording, x.bird, x.label.end + o.wait, LATER, False)
                                             for x in rivals]))
        return {"answered": float(np.mean(own)), "unanswered": float(np.mean(base)), "cases": len(own)}


def main():
    from colony import Colony

    table, colony = load(), Colony()
    single = OneAtATime(table)
    sound = table.sounds["call_shape"]
    left = centred(sound, table.stratum) - centred(table.covariates, table.stratum) @ np.linalg.lstsq(
        centred(table.covariates, table.stratum), centred(sound, table.stratum), rcond=None)[0]
    own = OwnVoice(table)
    delay = Delay(colony)
    result = {
        "own_voice": own.judge(), "own_voice_planted": [own.planted(s) for s in (0.0, 0.6, 0.9)],
        "covariates": single.table_of(table.covariates, COVARIATES),
        "sound_properties": single.table_of(left, Shape.NAMES),
        "delay": delay.curve(),
        "S1_undisturbed": delay.without(lambda o: o.recording.disturbed(o.label.start)),
        "S1_without_chorus": delay.without(lambda o: o.answered and o.next.who == CHORUS),
        "S2_rates": Return.rates(colony)}
    (HERE / "exploratory.json").write_text(json.dumps(result, indent=1))
    for name, value in result.items():
        for row in value if isinstance(value, list) else [value]:
            print(name, {k: round(v, 3) if isinstance(v, float) else v for k, v in row.items()})


if __name__ == "__main__":
    main()
