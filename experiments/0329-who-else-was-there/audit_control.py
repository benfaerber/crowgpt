"""Why crow-free windows follow the reported crow count.

    crowgpt/.venv/bin/python experiments/0329-who-else-was-there/audit_control.py

BirdNET's last layer is applied to the cached embeddings, which gives the exact
crow score of every window, including those the detector did not report.
"""

import json
import os
import sqlite3

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from pathlib import Path

import birdnetlib
import joblib
import numpy as np
from audit import Report
from audit_corpus import DATA, HERE, Corpus, Within, interval
from scipy.stats import rankdata, spearmanr

LABELS = HERE.parents[1] / "pipelines" / "ingest" / "crowtools" / "labels.json"
CORVIDS = ("crow", "raven", "rook", "jackdaw", "magpie", "corvus", "coloeus", "pica")


class LastLayer:
    """The species scores BirdNET would give a window, from its embedding."""

    def __init__(self):
        from tflite_runtime.interpreter import Interpreter

        folder = Path(birdnetlib.__file__).parent / "models" / "analyzer"
        network = Interpreter(str(folder / "BirdNET_GLOBAL_6K_V2.4_Model_FP32.tflite"), num_threads=1)
        network.allocate_tensors()
        place = {d["name"]: d["index"] for d in network.get_tensor_details()}
        self.weights = network.get_tensor(place["model/CLASS_DENSE_LAYER/MatMul"])
        self.bias = network.get_tensor(place["model/CLASS_DENSE_LAYER/BiasAdd/ReadVariableOp/resource"])
        names = [line.strip().lower() for line in (folder / "BirdNET_GLOBAL_6K_V2.4_Labels.txt").open()]
        self.crow = [i for i, n in enumerate(names) if "american crow" in n]
        self.corvid = [i for i, n in enumerate(names) if any(t in n for t in CORVIDS)]

    def logit(self, windows: np.ndarray, classes: list[int]) -> np.ndarray:
        return (windows @ self.weights[classes].T + self.bias[classes]).max(axis=1)


class Counting:
    def __init__(self):
        self.corpus = Corpus()
        self.windows = self.corpus.windows
        self.head = joblib.load(DATA / "experiments" / "0109-crow-count" / "count_head.joblib")
        layer = LastLayer()
        self.crow, self.corvid = (layer.logit(self.windows.embedding, c) for c in (layer.crow, layer.corvid))
        self.chance = 1 / (1 + np.exp(-np.clip(self.corvid, -15, 15)))
        self.several = self.head.predict_proba(self.windows.embedding)[:, 1]
        self.known = ~np.isnan(self.corpus.crows)

    def average(self, values: np.ndarray, keep: np.ndarray) -> np.ndarray:
        size = len(self.corpus.names)
        row = self.corpus.row[keep]
        with np.errstate(invalid="ignore"):
            return np.bincount(row, values[keep], size) / np.bincount(row, minlength=size)

    def follow(self, score: np.ndarray, sides: str = "held_out", group: np.ndarray | None = None,
               given: np.ndarray | None = None) -> np.ndarray:
        """Rank correlation with the reported count inside each observer."""
        group = self.corpus.observer if group is None else group
        use = self.known & ~np.isnan(score)
        if sides == "held_out":
            use &= self.corpus.test_side
        values = []
        who, count, score = group[use], self.corpus.crows[use], score[use]
        if given is not None:
            score, count = (self.cleaned(v, given[use], who) for v in (score, count))
        for person in np.unique(who):
            own = who == person
            if own.sum() >= 3 and len(set(count[own])) > 1 and len(set(score[own])) > 1:
                values.append(spearmanr(score[own], count[own]).statistic)
        return np.array(values)

    @staticmethod
    def cleaned(values: np.ndarray, given: np.ndarray, who: np.ndarray) -> np.ndarray:
        ranks = np.zeros(len(values))
        for person in np.unique(who):
            ranks[who == person] = rankdata(values[who == person]) / (who == person).sum()
        x, y = Within.centre(given, who), Within.centre(ranks, who)
        return np.round(y - x @ np.linalg.lstsq(x, y, rcond=None)[0], 9)

    def run(self) -> dict:
        c, w = self.corpus, self.windows
        quiet, calls = w.is_quiet, w.is_call
        head = lambda part: self.head.predict_proba(part)[:, 1]
        call, ground = head(c.calls), head(c.quiet)
        detected = (w.crow >= 0.1) & (w.corvid >= 0.1)
        sigmoid = 1 / (1 + np.exp(-np.clip(self.crow, -15, 15)))
        faint = self.average(self.corvid, quiet)
        place = np.array([f"{p}|{c.checklists.raw[n]['locId']}" for p, n in zip(c.observer, c.names)])
        level = self.average(w.level, quiet)
        effort = c.circumstances[:, 2:]
        out = {
            "last_layer_matches_cached_scores": round(float(np.abs(sigmoid - w.crow)[detected].max()), 5),
            "background_windows": int(quiet.sum()),
            "background_windows_with_corvid_score": {
                str(cut): round(float((self.chance[quiet] >= cut).mean()), 3) for cut in (0.03, 0.01, 0.003, 0.001)},
            "planned_control_mean_of_windows": interval(self.follow(self.average(self.several, calls))),
        }
        for sides in ("held_out", "everyone"):
            row = out[sides] = {}
            row["calls"] = interval(self.follow(call, sides))
            row["background"] = interval(self.follow(ground, sides))
            row["background_mean_of_windows"] = interval(self.follow(self.average(self.several, quiet), sides))
            for cut in (0.03, 0.01, 0.003):
                below, above = quiet & (self.chance < cut), quiet & (self.chance >= cut)
                row[f"background_corvid_below_{cut}"] = interval(self.follow(self.average(self.several, below), sides))
                row[f"background_corvid_from_{cut}"] = interval(self.follow(self.average(self.several, above), sides))
            row["faint_corvid_score_in_background"] = interval(self.follow(faint, sides))
            row["background_level"] = interval(self.follow(level, sides))
            row["calls_given_background"] = interval(self.follow(call, sides, given=ground[:, None]))
            row["background_given_calls"] = interval(self.follow(ground, sides, given=call[:, None]))
            row["background_given_faint_corvid"] = interval(self.follow(ground, sides, given=np.nan_to_num(faint)[:, None]))
            row["calls_given_effort_and_season"] = interval(self.follow(call, sides, given=effort))
            row["background_given_effort_and_season"] = interval(self.follow(ground, sides, given=effort))
            row["calls_same_place"] = interval(self.follow(call, sides, group=place))
            row["background_same_place"] = interval(self.follow(ground, sides, group=place))
        out["head_on_background_against"] = self.reads(ground, {
            "faint corvid score": faint, "level": level, "noise floor": self.average(w.noise, quiet),
            "species on the list": c.circumstances[:, 4], "summer": -c.circumstances[:, 6],
            "the same outing's calls": call, "level above the noise floor": self.average(w.level - w.noise, quiet)})
        out["calls_less_background"] = {
            sides: interval(self.follow(call, sides) - self.follow(ground, sides)) for sides in ("held_out", "everyone")}
        fresh = ~np.isin(c.names, self.trained_on())
        out["clean_against_random_background"] = self.thinned(quiet, quiet & (self.chance < 0.01))
        out["faint_crows_against_random_background"] = self.thinned(quiet, quiet & (self.chance >= 0.01))
        window_mean = self.average(self.several, calls)
        out["without_recordings_0109_learned_from"] = {"outings_dropped": int((~fresh).sum())} | {
            f"{name}_{sides}": interval(self.follow(np.where(fresh, score, np.nan), sides, group))
            for sides in ("held_out", "everyone") for name, score, group in (
                ("planned_control", window_mean, None), ("calls", call, None), ("background", ground, None),
                ("calls_same_place", call, place), ("background_same_place", ground, place))}
        new = [np.where(fresh, score, np.nan) for score in (call, ground)]
        out["without_recordings_0109_learned_from"]["calls_less_background_everyone"] = interval(
            self.follow(new[0], "everyone") - self.follow(new[1], "everyone"))
        out["without_recordings_0109_learned_from"]["calls_given_background_everyone"] = interval(
            self.follow(new[0], "everyone", given=np.nan_to_num(new[1])[:, None]))
        return out

    def thinned(self, quiet: np.ndarray, chosen: np.ndarray) -> dict:
        """The chosen background windows against as many drawn blindly from the same outings."""
        rows, need = np.flatnonzero(quiet), np.bincount(self.corpus.row[chosen], minlength=len(self.corpus.names))
        rng, drawn = np.random.default_rng(0), []
        for _ in range(200):
            order = rows[np.lexsort((rng.random(len(rows)), self.corpus.row[rows]))]
            row = self.corpus.row[order]
            keep = np.zeros(len(quiet), dtype=bool)
            keep[order[np.arange(len(row)) - np.searchsorted(row, row) < need[row]]] = True
            drawn.append(self.follow(self.average(self.several, keep), "everyone").mean())
        calls = np.where(need > 0, self.average(self.several, self.windows.is_call), np.nan)
        return {"chosen": interval(self.follow(self.average(self.several, chosen), "everyone")),
                "as_many_at_random_mean": round(float(np.mean(drawn)), 4),
                "as_many_at_random_p5_p95": [round(float(v), 4) for v in np.percentile(drawn, [5, 95])],
                "calls_on_the_same_outings": interval(self.follow(calls, "everyone"))}

    def trained_on(self) -> list[str]:
        labelled = {key.split("-")[0] for key, flags in json.loads(LABELS.read_text())["labels"].items()
                    if flags.get("crowCount") in (1, 2, 4)}
        with sqlite3.connect(f"file:{DATA / 'corvid.db'}?mode=ro", uri=True) as database:
            known = {i for i, ref in database.execute("SELECT id, source_ref FROM recordings WHERE source = 'macaulay'")
                     if ref in labelled}
        used = np.isin(self.windows.recording, list(known))
        return sorted(set(self.windows.checklist[used]))

    def reads(self, score: np.ndarray, against: dict[str, np.ndarray]) -> dict:
        people, result = self.corpus.observer, {}
        for name, values in against.items():
            found = []
            for person in np.unique(people):
                own = people == person
                if own.sum() >= 3 and len(set(values[own])) > 1:
                    found.append(spearmanr(score[own], values[own]).statistic)
            result[name] = interval(np.array(found))
        return result


if __name__ == "__main__":
    Report.save("control", Counting().run())
