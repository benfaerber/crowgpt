"""Exploratory, written after the sealed score was known. None of this was in the plan.

  nice -n 10 pipelines/representation/.venv-birdnet/bin/python -I \
      experiments/0327-fresh-witnesses/followup.py
"""

import importlib.util
import json
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
from scipy.signal import sosfilt, sosfiltfilt  # noqa: E402

import extract as X  # noqa: E402
import rule as R  # noqa: E402
from fetch import Audio  # noqa: E402
from witnesses import HERE, OUT  # noqa: E402

# extract.py already imported another experiment's module under the name "run"
spec = importlib.util.spec_from_file_location("scoring", HERE / "run.py")
scoring = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scoring)

CLEAR_CALL, LAID_AT, PER_RECORDING = 18.0, 12.0, 3


class Swap:
    """The same calls over somebody else's background, flying and perched in equal measure."""

    def __init__(self, table, seed=327):
        self.table, self.rng = table, np.random.default_rng(seed)
        self.donors = {c: [i for i, r in enumerate(table.rows)
                           if len(r["item"]["quiet"]) and table.flying[i] == c] for c in (0, 1)}

    def tasks(self):
        slug, who = self.table.column("slug"), self.table.column("who")
        for i, row in enumerate(self.table.rows):
            item = row["item"]
            clear = [j for j in np.argsort(-item["height"]) if item["height"][j] >= CLEAR_CALL]
            if not clear:
                continue
            grounds = []
            for c in (0, 1):
                others = [k for k in self.donors[c] if who[k] != who[i]]
                same = [k for k in others if slug[k] == slug[i]]
                grounds.append(int(self.rng.choice(same or others)))
            yield i, clear[:PER_RECORDING], grounds


def tile(sound, length, fade=X.SR // 100):
    """Repeat a short background with crossfades until it covers a call."""
    ramp = np.linspace(0, 1, fade, dtype=np.float32)
    sound = sound.copy()
    sound[:fade] = sound[:fade] * ramp + sound[-fade:] * ramp[::-1]
    return np.resize(sound[:-fade], length)


def lay(path, spans, grounds):
    """Embeddings of one recording's calls over each donor's background, at one height."""
    y = X.decode(path)[0]
    band = X.prior.butter(4, [700 / (X.SR / 2), 4500 / (X.SR / 2)], btype="band", output="sos")
    out = []
    for donor, quiet in grounds:
        source = X.decode(donor)[0]
        longest = max(quiet, key=lambda q: q[1] - q[0])
        ground = source[int(longest[0] * X.SR):int(longest[1] * X.SR)]
        for on, off in spans:
            call = y[int(max(0, on - 0.02) * X.SR):int((off + 0.02) * X.SR)]
            bed = tile(ground, len(call))
            gain = X.rms(sosfilt(band, call)) / X.rms(sosfilt(band, bed)) * 10 ** (-LAID_AT / 20)
            mixed = np.pad((call + gain * bed).astype(np.float32), X.SR // 10)
            cutter = X.Cutter(X._ear, mixed, None)
            out.append(cutter.embed(0.12, 0.12 + off - on))
    return np.array(out).reshape(len(grounds), len(spans), -1).mean(1)


AIR_HZ = (0, 125, 250, 500, 1000, 2000, 4000, 8000, 24000)
AIR_DB_PER_KM = (0, 0.4, 1.0, 1.9, 3.7, 9.7, 32.8, 117, 1000)  # ISO 9613, 10 C, 70 % humidity
EXTRA_METRES = (0, 100, 200, 400)


NARROW_HZ = (500, 2500)  # 100 m of air costs about 1.4 dB at the top of this band


def through_air(path, spans, distances=EXTRA_METRES, narrow=False):
    """The same calls after the treble that extra metres of air would take away."""
    y, out = X.decode(path)[0], []
    sos = X.prior.butter(8, [f / (X.SR / 2) for f in NARROW_HZ], btype="band", output="sos")
    for metres in distances:
        for on, off in spans:
            call = np.pad(y[int(max(0, on - 0.02) * X.SR):int((off + 0.02) * X.SR)], X.SR // 10)
            call = sosfiltfilt(sos, call) if narrow else call
            spectrum = np.fft.rfft(call)
            loss = np.interp(np.fft.rfftfreq(len(call), 1 / X.SR), AIR_HZ, AIR_DB_PER_KM)
            far = np.fft.irfft(spectrum * 10 ** (-loss * metres / 20000), len(call))
            out.append(X.Cutter(X._ear, far.astype(np.float32), None).embed(0.12, 0.12 + off - on))
    return np.array(out).reshape(len(distances), len(spans), -1).mean(1)


class Followup:
    def __init__(self):
        self.rules = pickle.loads((OUT / "frozen.pkl").read_bytes())
        self.table = R.tables()[1]
        self.call = self.rules["call"].score(self.table)
        self.quiet_same = self.rules["call"].score(self.table, "quiet")
        self.quiet_own = self.rules["quiet"].score(self.table)

    def swapped(self):
        tasks = list(Swap(self.table).tasks())
        rows = self.table.rows
        with ProcessPoolExecutor(3, initializer=X.start) as pool:
            jobs = [pool.submit(lay, Audio.path(rows[i]), rows[i]["item"]["calls"][calls],
                                [(Audio.path(rows[g]), rows[g]["item"]["quiet"]) for g in grounds])
                    for i, calls, grounds in tasks]
            beds = np.array([j.result() for j in jobs])
        rule = self.rules["call"]
        scores = rule.model.decision_function(
            rule._scale(beds.reshape(-1, beds.shape[-1]))).reshape(-1, 2)
        kept = [i for i, _, _ in tasks]
        part = self.table.subset(np.isin(np.arange(len(rows)), kept))
        trial = scoring.Trial(part, None)
        y = part.flying
        own = self.call[kept]
        return {
            "recordings": len(kept),
            "calls_over_their_own_background": trial.report(own),
            "calls_over_both_kinds_of_background": trial.report(scores.mean(1)),
            "calls_over_perched_background": trial.report(scores[:, 0], False),
            "calls_over_flying_background": trial.report(scores[:, 1], False),
            "mean_score_shift_from_flying_background": round(float((scores[:, 1] - scores[:, 0]).mean()), 3),
            "mean_score_gap_flying_minus_perched_calls": round(
                float(scores.mean(1)[y == 1].mean() - scores.mean(1)[y == 0].mean()), 3)}

    def farther(self):
        """How far does distance alone push a perched call towards flying?"""
        rows, rule = self.table.rows, self.rules["call"]
        with ProcessPoolExecutor(3, initializer=X.start) as pool:
            jobs = [pool.submit(through_air, Audio.path(r), r["item"]["calls"][
                np.argsort(-r["item"]["height"])[:PER_RECORDING]]) for r in rows]
            beds = np.array([j.result() for j in jobs])
        scores = rule.model.decision_function(
            rule._scale(beds.reshape(-1, beds.shape[-1]))).reshape(len(rows), -1)
        y = self.table.flying
        return {"gap_flying_minus_perched": round(float(scores[y == 1, 0].mean() - scores[y == 0, 0].mean()), 3),
                "shift_of_perched_calls": {str(m): round(float((scores[y == 0, j] - scores[y == 0, 0]).mean()), 3)
                                           for j, m in enumerate(EXTRA_METRES)}}

    def narrow_band(self):
        """Same settings, trained and tested on 500 to 2500 Hz, where distance costs little."""
        corpus, settings = R.tables()[0], self.rules["call"]

        def embed(table, distances):
            with ProcessPoolExecutor(3, initializer=X.start) as pool:
                jobs = [pool.submit(through_air, Audio.path(r), r["item"]["calls"], distances, True)
                        for r in table.rows]
                return np.array([j.result() for j in jobs])

        def swap(table, beds):
            part = table.subset(np.ones(len(table.rows), bool))
            part.rows = [r | {"item": r["item"] | {"embeddings": b[None]}}
                         for r, b in zip(table.rows, beds)]
            return part

        rule = R.Rule(settings.kind, settings.strength, settings.adjust)
        narrow_corpus = swap(corpus, embed(corpus, (0,))[:, 0])
        rule.fit(narrow_corpus)
        setting = {"kind": settings.kind, "strength": settings.strength, "adjust": settings.adjust}
        development = R.Development(narrow_corpus)
        narrow = development.out_of_fold(**setting)
        full = R.Development(corpus).out_of_fold(**setting)
        gap = development.ranking.bootstrap([full, narrow])
        beds, y = embed(self.table, EXTRA_METRES), self.table.flying
        scores = np.array([rule.score(swap(self.table, beds[:, j])) for j in range(len(EXTRA_METRES))])
        trial = scoring.Trial(self.table)
        return trial.report(scores[0]) | {
            "full_minus_narrow_sealed": trial.against(self.call, scores[0])["call_minus_background"],
            "full_minus_narrow_sealed_interval":
                trial.against(self.call, scores[0])["difference_interval"],
            "corpus_folds_full_and_narrow": [round(development.ranking.score(s), 3)
                                             for s in (full, narrow)],
            "corpus_folds_difference_interval": scoring.interval(gap[:, 0] - gap[:, 1]),
            "gap_flying_minus_perched": round(float(scores[0][y == 1].mean() - scores[0][y == 0].mean()), 3),
            "shift_of_perched_calls": {str(m): round(float((scores[j] - scores[0])[y == 0].mean()), 3)
                                       for j, m in enumerate(EXTRA_METRES)}}

    def within_person(self):
        has = np.isfinite(self.quiet_same) & np.isfinite(self.quiet_own)
        trial = scoring.Trial(self.table.subset(has), None, True)
        return {"same_rule": trial.against(self.call[has], self.quiet_same[has]),
                "own_rule": trial.against(self.call[has], self.quiet_own[has])}

    def similar_background(self):
        """Only pairs whose backgrounds the background rule finds alike."""
        has = np.isfinite(self.quiet_own)
        table, q = self.table.subset(has), self.quiet_own[has]
        trial = scoring.Trial(table)
        trial.ranking.allowed &= np.abs(q[:, None] - q[None]) <= 0.5 * q.std()
        return {"calls": trial.report(self.call[has], False), "background": trial.report(q, False)}

    def measurements(self):
        corpus = R.tables()[0]
        names = X.prior.exp103.CAW_FEATURE_NAMES[:15]
        out = {}
        for j, name in enumerate(names):
            out[name] = [round(R.Ranking(t).score(t.features("prosody")[:, j]), 3)
                         for t in (corpus, self.table)]
        return out

    def duration_gap(self):
        """Average flying minus perched difference over the matched pairs, in ms."""
        ranking = R.Ranking(self.table)
        pairs, share = ranking._pairs(ranking.y)
        weight = pairs * share[:, None] * share[None]
        spans = [r["item"]["calls"] for r in self.table.rows]
        values = {"width": scoring.recording_value(self.table, "width"),
                  "onset_to_offset": np.array([np.median(c[:, 1] - c[:, 0]) for c in spans])}
        return {k: round(float((weight * (v[:, None] - v[None])).sum() / weight.sum() * 1000), 1)
                for k, v in values.items()}

    def run(self):
        return {"swapped_background": self.swapped(), "farther": self.farther(),
                "narrow_band": self.narrow_band(), "within_person": self.within_person(),
                "similar_background": self.similar_background(),
                "duration_gap_ms": self.duration_gap(),
                "measurements_corpus_then_sealed": self.measurements()}


if __name__ == "__main__":
    results = Followup().run()
    (HERE / "exploratory.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))
