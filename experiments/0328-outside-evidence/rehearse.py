"""Does the instrument hear callers, and would the bar find a planted effect?

  nice -n 10 pipelines/representation/.venv-birdnet/bin/python -I \
      experiments/0328-outside-evidence/rehearse.py
"""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

os.environ.update(CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "crowgpt" / "src"))

import numpy as np  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import balanced_accuracy_score  # noqa: E402
from sklearn.model_selection import GroupKFold, cross_val_predict  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

from choose import Choice, load  # noqa: E402
from colony import DEVELOPMENT, HERE  # noqa: E402
from crowgpt.progress import Run  # noqa: E402
from rule import LeaveOneBirdOut, Rule, Verdict, centred  # noqa: E402
from sounds import Shape  # noqa: E402

PROPERTIES = ("log_length", "log_centroid", "harmonicity", "roughness")
STRENGTHS = (0.0, 0.3, 0.45, 0.6, 0.9)
REPEATS = 200


class Callers:
    """Name the caller in recordings the model has not met."""

    def __init__(self, table, colony="Strasbourg", least=25):
        here = table.colony == colony
        names, counts = np.unique(table.bird[here], return_counts=True)
        self.rows = np.flatnonzero(here & np.isin(table.bird, names[counts >= least]))
        self.table = table

    def accuracy(self, of, name):
        x = self.table.blocks([name], of)[0][self.rows]
        y, groups = self.table.bird[self.rows], self.table.recording[self.rows]
        model = make_pipeline(StandardScaler(), LogisticRegression(C=0.01, class_weight="balanced", max_iter=3000))
        guess = cross_val_predict(model, x, y, groups=groups, cv=GroupKFold(5))
        return float(balanced_accuracy_score(y, guess))

    def report(self):
        out = {f"{of}_{name}": self.accuracy(of, name) for of in ("call", "before") for name in ("shape", "ear")}
        return out | {"birds": len(set(self.table.bird[self.rows])), "calls": len(self.rows)}


class Planted:
    """Hand the real answer times to openings chosen by one measured property."""

    def __init__(self, table):
        self.table = table
        z = centred(table.covariates, table.stratum)
        x = centred(table.sounds["call_shape"], table.stratum)
        x = x - z @ np.linalg.lstsq(z, x, rcond=None)[0]
        self.x = x / x.std(0)

    def deal(self, name, strength, rng):
        pull = strength * self.x[:, Shape.NAMES.index(name)]
        answered, wait = self.table.answered.copy(), self.table.wait.copy()
        for stratum in np.unique(self.table.stratum[answered]):
            group = np.flatnonzero(self.table.stratum == stratum)
            for t in np.sort(wait[group][answered[group]]):
                i = group[answered[group] & (wait[group] == t)][0]
                risk = group[(wait[group] > t) | (group == i)]
                chance = np.exp(pull[risk] - pull[risk].max())
                j = rng.choice(risk, p=chance / chance.sum())
                answered[[i, j]], wait[[i, j]] = answered[[j, i]], wait[[j, i]]
        return answered, wait, pull


class Rehearsal:
    def __init__(self, table):
        self.table, self.planted = table, Planted(table)
        self.choice = Choice(table)
        birds = sorted(set(table.bird))
        self.held = LeaveOneBirdOut(table, [b for b in birds if b not in DEVELOPMENT], birds)

    def once(self, strength, seed):
        rng = np.random.default_rng([328, int(strength * 100), seed])
        answered, wait, pull = self.planted.deal(PROPERTIES[seed % len(PROPERTIES)], strength, rng)
        best = self.choice.best(answered, wait)
        fair = self.held.fair(answered, wait)
        score, control = (self.held.scores(Rule(best["representation"], best["ridge"], of), answered, wait)
                          for of in ("call", "before"))
        verdict = Verdict(self.held, fair, draws=1000).judge(score, control, draws=200)
        truth = fair.each(pull[self.held.rows]).mean() if strength else 0.5
        return {"strength": strength, "property": PROPERTIES[seed % len(PROPERTIES)], "truth": float(truth),
                "chosen": best["representation"], **verdict}


_rehearsal = None


def start():
    global _rehearsal
    _rehearsal = Rehearsal(load())


def work(strength, seed):
    return _rehearsal.once(strength, seed)


def main():
    report = {"callers": {c: Callers(load(), c).report() for c in ("Strasbourg", "Cambridge")}}
    print(report)
    jobs = [(s, r) for r in range(REPEATS) for s in STRENGTHS]
    run, found = Run("0328 planted answers", ["planted"]), []
    with run.stage("planted") as stage, ProcessPoolExecutor(3, initializer=start) as pool:
        for future in as_completed([pool.submit(work, *j) for j in jobs]):
            found.append(future.result())
            stage.update(len(found), len(jobs))
    report["planted"] = []
    for strength in STRENGTHS:
        part = [f for f in found if f["strength"] == strength]
        report["planted"].append({
            "strength": strength, "repeats": len(part),
            "true_score": float(np.mean([f["truth"] for f in part])),
            "found_score": float(np.mean([f["score"] for f in part])),
            "passed": float(np.mean([f["passed"] for f in part])),
            "parts": np.mean([f["bar"] for f in part], axis=0).tolist(),
            "passed_by_property": {p: float(np.mean([f["passed"] for f in part if f["property"] == p]))
                                   for p in PROPERTIES}})
        print(report["planted"][-1])
    (HERE / "rehearsal.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
