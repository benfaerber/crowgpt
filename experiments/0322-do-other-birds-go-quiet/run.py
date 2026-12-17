"""Score the change in songbird activity after crow bouts. Needs settings.json, written by choose.py.

    pipelines/representation/.venv-birdnet/bin/python experiments/0322-do-other-birds-go-quiet/run.py

Order from scratch: moments.py development, alarm.py cut, alarm.py fit,
mixtures.py, choose.py, moments.py test, run.py.
"""

from __future__ import annotations

import json
from collections import Counter

import joblib
import numpy as np
from activity import Contrast, Names, Rules, by_person, one_sample, summary
from alarm import TARGETS
from corpus import CROW_SURE, DATA_DIR, EMBEDDINGS, HERE, OUT, Corpus, CrowTrack
from moments import Moment
from scipy.signal import fftconvolve

BAR, NULL_BAND, ALARM_BAR, MIN_HEAD_AUC = 0.06, 0.12, 0.12, 0.70
COVARIATES = ("loudness", "crowd", "log_length", "log_caws")


class Copies:
    """The same sound under another person's name, found by lining up crow-band envelopes."""

    SAME, PIECE = 0.95, 300

    def __init__(self, corpus: Corpus):
        self.corpus = corpus

    def across_people(self, moments: list[Moment]) -> set[int]:
        first = {}
        for m in moments:
            first.setdefault(m.rid, m)
        ids = sorted(first)
        whole = [self.corpus.line(r)["frame_db"][:, 2].astype(float) for r in ids]
        ends = np.cumsum([len(w) for w in whole])
        tape, copies = np.concatenate(whole), set()
        total, square = np.cumsum(np.r_[0, tape]), np.cumsum(np.r_[0, tape ** 2])
        n = self.PIECE
        mean = (total[n:] - total[:-n]) / n
        spread = np.sqrt(np.maximum((square[n:] - square[:-n]) / n - mean ** 2, 1e-6))
        for i, rid in enumerate(ids):
            at = int(min(max(0, (first[rid].on - 7) * 20), len(whole[i]) - n))
            piece = whole[i][at:at + n]
            if len(piece) < n:
                continue
            piece = (piece - piece.mean()) / (piece.std() + 1e-9)
            match = fftconvolve(tape, piece[::-1], "valid") / (n * spread)
            owners = np.searchsorted(ends, np.flatnonzero(match > self.SAME), side="right")
            for j in set(owners.tolist()) - {i}:
                if ids[j] < rid and first[ids[j]].who != first[rid].who:
                    copies.add(rid)
        return copies


class CallTraits:
    """What the caws of a bout are like: alarm score, loudness, crowd, length and number."""

    def __init__(self, corpus: Corpus):
        self.corpus = corpus
        self.heads = {t: joblib.load(OUT / f"head_{t.replace(' ', '_')}.joblib") for t in TARGETS}
        self.crowd_head = joblib.load(DATA_DIR / "experiments" / "0109-crow-count" / "count_head.joblib")

    def __call__(self, moment: Moment) -> dict:
        caws, mine = moment.caws, moment.within()
        vector = moment.vectors[mine].astype(np.float64).mean(0)[None]
        scores = {t: float(h["model"].decision_function(vector)[0]) for t, h in self.heads.items()}
        return {**scores, **{f"{t} yes": float(scores[t] >= self.heads[t]["cut"]) for t in scores},
                "loudness": float(np.median(caws[mine, 4])), "crowd": self.crowd(moment),
                "log_length": float(np.log(moment.off - moment.on)), "log_caws": float(np.log(mine.sum()))}

    def crowd(self, moment: Moment) -> float:
        first, last = moment.facts["windows"]
        scores = CrowTrack.read(self.corpus.line(moment.rid), self.corpus.species).scores[first:last + 1]
        vectors = np.load(EMBEDDINGS / f"r{moment.rid}.npy")[first:last + 1][scores >= CROW_SURE]
        return float(self.crowd_head.predict_proba(vectors.astype(np.float32))[:, 1].mean())


class Half:
    """All moments of one half of people, with one measure."""

    def __init__(self, name: str, measure: str, corpus: Corpus):
        self.measure, self.rules, self.corpus = measure, Rules(Names()), corpus
        everything = joblib.load(OUT / f"moments_{name}.joblib")
        usable = [m for m in everything if self.rules.refusal(m) is None]
        copies = Copies(corpus).across_people(usable)
        self.moments = [m for m in everything if m.rid not in copies]
        self.tally = {kind: dict(Counter(self.rules.refusal(m) or "kept" for m in self.moments if m.kind == kind))
                      for kind in ("bout", "free")} | {"recordings_copied_across_people": len(copies)}
        self.traits_of = CallTraits(corpus)

    def kept(self, kind: str, rules: Rules | None = None) -> list[Moment]:
        return [m for m in self.moments if m.kind == kind and (rules or self.rules).refusal(m) is None]

    def contrast(self, rules: Rules | None = None, measure: str | None = None) -> Contrast:
        rules, measure = rules or self.rules, measure or self.measure
        return Contrast(*(by_person(rows, [rules.change(m, measure) for m in rows])
                          for rows in (self.kept("bout", rules), self.kept("free", rules))))

    def difference_of(self, value) -> dict:
        sides = (by_person(rows, [value(m) for m in rows]) for rows in (self.kept("bout"), self.kept("free")))
        return Contrast(*sides).report()


class FirstQuestion:
    def __init__(self, half: Half, artefact: dict):
        self.half, self.artefact = half, artefact

    def report(self) -> dict:
        contrast = self.half.contrast()
        primary, paired = contrast.report(), contrast.paired()
        centre = primary["estimate"] - self.artefact["estimate"]
        error = float(np.hypot(primary["se"], self.artefact["se"]))
        corrected = {"estimate": centre, "interval": [centre - 1.96 * error, centre + 1.96 * error]}
        return {"moments": {k: len(self.half.kept(k)) for k in ("bout", "free")}, "primary": primary,
                "less_crow_added": corrected, "same_people_paired": paired,
                "verdict": self.verdict(primary, corrected, paired)}

    @staticmethod
    def verdict(primary: dict, corrected: dict, paired: dict) -> str:
        clear = lambda r: r["interval"][0] > 0 or r["interval"][1] < 0  # noqa: E731
        if (clear(primary) and clear(corrected) and abs(primary["estimate"]) >= BAR
                and np.sign(primary["estimate"]) == np.sign(paired["estimate"])):
            return "passes"
        return "null" if max(map(abs, primary["interval"])) < NULL_BAND else "underpowered"

    def controls(self) -> dict:
        half, rules = self.half, self.half.rules
        change = lambda **k: half.contrast(rules.but(**k)).report()  # noqa: E731
        last = lambda m, side, k: rules.names.best(m.windows[side, k])  # noqa: E731
        return {
            "other_measures": {m: half.contrast(measure=m).report() for m in ("named", "busy", "notes") if m != half.measure},
            "background_db": half.difference_of(lambda m: m.facts["floor_after"][0] - m.facts["floor_before"][0]),
            "faint_crow_score": half.difference_of(lambda m: self.faint(m, "after") - self.faint(m, "before")),
            "three_seconds": change(span=3.0), "nine_seconds": change(span=9.0), "no_crow_at_0.03": change(crow_free=0.03),
            "songbird_at_0.5": change(present=0.5),
            "already_falling_before_the_bout": half.difference_of(
                lambda m: ratio(last(m, "before", 2), last(m, "before", 0))),
            "recovering_after_the_bout": half.difference_of(lambda m: ratio(last(m, "after", 0), last(m, "after", 2)))}

    @staticmethod
    def faint(moment: Moment, side: str) -> float:
        return float(np.mean([moment.windows[side, k]["corvus"] for k in (0, 1, 2)]))


def ratio(first: float, second: float) -> float:
    return (second - first) / (second + first) if first + second > 0 else float("nan")


class SecondQuestion:
    """D against alarm-likeness with loudness, crowd, length and number of caws held fixed."""

    def __init__(self, half: Half, draws: int = 5000):
        self.half, self.draws = half, draws
        self.bouts = half.kept("bout")
        self.traits = [half.traits_of(m) for m in self.bouts]
        self.free = [m for m in half.kept("free")]
        by_recording: dict[int, list[dict]] = {}
        for m, t in zip(self.bouts, self.traits):
            by_recording.setdefault(m.rid, []).append(t)
        self.free = [m for m in self.free if m.rid in by_recording]
        self.free_traits = [{k: float(np.mean([t[k] for t in by_recording[m.rid]])) for k in self.traits[0]} for m in self.free]

    def slope(self, moments: list[Moment], traits: list[dict], term: str, standardise: bool = False) -> dict:
        change = [self.half.rules.change(m, self.half.measure) for m in moments]
        moments, traits, y = zip(*[(m, t, d) for m, t, d in zip(moments, traits, change) if np.isfinite(d)])
        y = np.array(y)
        X = np.array([[t[term], *(t[c] for c in COVARIATES)] for t in traits])
        who = np.array([m.who for m in moments])
        X[:, 1:] = (X[:, 1:] - X[:, 1:].mean(0)) / (X[:, 1:].std(0) + 1e-9)
        if standardise:
            X[:, 0] = (X[:, 0] - X[:, 0].mean()) / X[:, 0].std()
        X = np.column_stack([np.ones(len(X)), X])
        names, index = np.unique(who, return_inverse=True)
        weight = 1 / np.bincount(index)[index]
        gram = np.zeros((len(names), X.shape[1], X.shape[1]))
        cross = np.zeros((len(names), X.shape[1]))
        np.add.at(gram, index, weight[:, None, None] * X[:, :, None] * X[:, None, :])
        np.add.at(cross, index, (weight * y)[:, None] * X)
        solve = lambda g, c: float(np.linalg.lstsq(g, c, rcond=None)[0][1])  # noqa: E731
        rng = np.random.default_rng(322)
        boot = []
        for _ in range(self.draws):
            pick = rng.integers(0, len(names), len(names))
            boot.append(solve(gram[pick].sum(0), cross[pick].sum(0)))
        return summary(solve(gram.sum(0), cross.sum(0)), np.array(boot)) | {"moments": len(y), "people": len(names)}

    def report(self) -> dict:
        yes = np.array([t["alarm-like yes"] for t in self.traits])
        who = np.array([m.who for m in self.bouts])
        main, free = self.slope(self.bouts, self.traits, "alarm-like yes"), self.slope(self.free, self.free_traits, "alarm-like yes")
        clear = lambda r: r["interval"][0] > 0 or r["interval"][1] < 0  # noqa: E731
        shared = clear(free) and np.sign(free["estimate"]) == np.sign(main["estimate"])
        return {"alarm_like_bouts": int(yes.sum()), "other_bouts": int((1 - yes).sum()),
                "people_with_alarm_like": len(set(who[yes == 1])), "people_with_other": len(set(who[yes == 0])),
                "difference": main, "same_recordings_call_free": free,
                "counts": bool(clear(main) and abs(main["estimate"]) >= ALARM_BAR and not shared),
                "score_per_sd": self.slope(self.bouts, self.traits, "alarm-like", True),
                "project_alarm_call_yes": self.slope(self.bouts, self.traits, "alarm call yes"),
                "loudness_per_sd": self.slope(self.bouts, [{**t, "x": t["loudness"], "loudness": 0.0} for t in self.traits], "x", True),
                "bouts_at_change": {k: one_sample(np.array(list(by_person(
                    [m for m, f in zip(self.bouts, yes == v) if f],
                    [self.half.rules.change(m, self.half.measure) for m, f in zip(self.bouts, yes == v) if f]).values())),
                    np.random.default_rng(0)) for k, v in (("alarm_like", 1), ("other", 0))}}


def holm(p: list[float]) -> list[float]:
    order, out, high = np.argsort(p), [0.0] * len(p), 0.0
    for rank, i in enumerate(order):
        high = max(high, min(1.0, p[i] * (len(p) - rank)))
        out[i] = high
    return out


def main():
    settings = json.loads((HERE / "settings.json").read_text())
    chosen = settings["candidates"][settings["chosen"]]
    corpus, report = Corpus(), {"measure": settings["chosen"]}
    for name in ("test", "development"):
        half = Half(name, settings["chosen"], corpus)
        first, second = FirstQuestion(half, chosen["crow_added"]), SecondQuestion(half)
        one, two = first.report(), second.report()
        one["p_holm"], two["p_holm"] = holm([one["primary"]["p"], two["difference"]["p"]])
        report[name] = {"tally": half.tally, "question_1": one, "question_2": two, "controls": first.controls()}
    (HERE / "results.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
