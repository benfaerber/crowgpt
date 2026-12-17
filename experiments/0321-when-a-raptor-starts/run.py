"""0321 part 2: does calling change when a raptor is first heard?

    PY=pipelines/representation/.venv-birdnet/bin/python; D=experiments/0321-when-a-raptor-starts
    $PY $D/scan.py; $PY $D/events.py; $PY $D/review.py     then fill review.json by eye
    $PY $D/overlay.py sounds; $PY $D/overlay.py mix 0
    $PY $D/run.py measure placebo; $PY $D/run.py settings   writes settings.json, commit it
    $PY $D/overlay.py mix 1; $PY $D/run.py measure raptor; $PY $D/run.py test
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
from events import Event
from measure import LEVEL, NEW, OVER, PEAK, START, Crowd, Estimator, Listener, quiet_background
from scan import OUT, TIMELINES, WORKERS, Run, Scanner
from scipy.stats import norm

HERE = Path(__file__).resolve().parent
MEASURED = OUT / "measured"
EXPECTED_EVENTS = 40
NULL_BAND = 0.22
MATCHES = 3
DRAWS = 10_000


class Measurer:
    """Runs the counter over events in worker processes and saves every judged sound."""

    listener: Listener | None = None
    crowd: Crowd | None = None

    @classmethod
    def start(cls):
        cls.listener, cls.crowd = Listener(), Crowd()

    @classmethod
    def one(cls, raw: dict) -> dict:
        event = Event(**raw)
        audio = Scanner.decode(event.path)
        newcomers = cls.listener.newcomers(event.kind, event.species)
        heard = cls.listener.hear(audio, event.before, event.after, newcomers)
        shapes = {b: cls.listener.shapes(audio, event.before, event.after, r) for b, r in heard.items()}
        line = np.load(TIMELINES / f"r{event.id}.npz")
        crow = np.zeros(len(line["start"]))
        mine = cls.listener.species.corvus[line["species"]]
        np.maximum.at(crow, line["window"][mine], line["confidence"][mine])
        share = [float((crow[(line["start"] >= a - 1e-3) & (line["start"] + 3 <= b + 1e-3)] >= 0.25).mean())
                 for a, b in (event.before, event.after)]
        return {**raw, "heard": {b: r.round(4).tolist() for b, r in heard.items()},
                "shapes": {b: s.round(5).tolist() for b, s in shapes.items()},
                "crowd": [cls.crowd(event.id, event.before), cls.crowd(event.id, event.after, newcomers)],
                "share": share,
                "background": [quiet_background(audio, s, heard) for s in (event.before, event.after)]}

    @classmethod
    def all(cls, kind: str):
        events = [e for e in json.loads((OUT / "candidates.json").read_text()) if e["kind"] == kind]
        MEASURED.mkdir(exist_ok=True)
        path, same = MEASURED / f"{kind}.json", lambda e: (e["id"], e["onset"], e["side"], e["species"])
        before = {same(r): r for r in json.loads(path.read_text())} if path.exists() else {}
        results = [before[same(e)] for e in events if same(e) in before]
        todo = [e for e in events if same(e) not in before]
        run = Run(f"0321 measure {kind}", ["events"])
        with run.stage("events") as stage, ProcessPoolExecutor(WORKERS, initializer=cls.start) as pool:
            for done, future in enumerate(as_completed([pool.submit(cls.one, e) for e in todo]), 1):
                results.append(future.result())
                stage.update(done, len(todo))
        path.write_text(json.dumps(sorted(results, key=lambda r: r["id"])))
        print(kind, len(results))


def arrays(heard: dict) -> dict[str, np.ndarray]:
    return {band: np.array(rows).reshape(-1, 9) for band, rows in heard.items()}


class Overlays:
    """What the counter reports when the crows cannot have heard the newcomer."""

    def __init__(self, half: int):
        self.mixes = json.loads((OUT / "overlay" / f"mix_{half}.json").read_text())

    def artefact(self, estimator: Estimator, kind: str, minimum: int = 2) -> dict:
        added, total = [], []
        for mix in self.mixes:
            if mix["kind"] != kind or mix["outcome"] != "ok":
                continue
            before = (mix["onset"] - mix["side"], mix["onset"])
            after = (mix["onset"] + 1.5, mix["onset"] + 1.5 + mix["side"])
            mixed, clean = arrays(mix["mixed"]), arrays(mix["clean"])
            if len(estimator.caws(mixed, before)) < minimum:
                continue
            a, b = estimator.change(mixed, before, after), estimator.change(clean, before, after)
            if np.isfinite(a) and np.isfinite(b):
                added.append(a - b)
                total.append(a)
        rng = np.random.default_rng(0)
        picks = rng.integers(len(added), size=(2000, len(added)))
        describe = lambda x: {"mean": float(np.mean(x)), "interval": np.percentile(np.array(x)[picks].mean(1), [2.5, 97.5]).tolist()}  # noqa: E731
        return {"mixtures": len(added), "masking": describe(added), "whole": describe(total)}


class Table:
    """Measured events of one kind, with changes under one estimator."""

    def __init__(self, kind: str, estimator: Estimator, keep=lambda e: True):
        self.estimator = estimator
        self.rows = []
        for raw in json.loads((MEASURED / f"{kind}.json").read_text()):
            if not keep(raw):
                continue
            heard, event = arrays(raw["heard"]), Event(**{k: raw[k] for k in Event.__dataclass_fields__})
            caws = estimator.caws(heard, event.before)
            change = estimator.change(heard, event.before, event.after)
            if len(caws) < 2 or not np.isfinite(change):
                continue
            self.rows.append({**raw, "change": change, "caws": len(caws), **self.secondary(raw, heard, event)} | {
                "level": float(np.median(heard[estimator.events][caws][:, OVER]))})

    def secondary(self, raw: dict, heard: dict, event: Event) -> dict:
        rows, shapes = heard[self.estimator.events], np.array(raw["shapes"][self.estimator.events]).reshape(-1, 4)
        sides = [self.estimator.caws(heard, s) for s in (event.before, event.after)]
        clean = [s[rows[s, NEW] < 0.1] for s in sides]
        out = dict.fromkeys(("duration", "interval", "peak_hz", "harshness", "loudness"), np.nan)
        if min(map(len, clean)) >= 3:
            a, b = (np.median(shapes[s], axis=0) for s in clean)
            gaps = [np.diff(rows[s, START]) for s in clean]
            gaps = [g[g < 2] for g in gaps]
            out["duration"], out["peak_hz"], out["harshness"] = np.log(b[:3] / a[:3])
            out["loudness"] = float(np.median(rows[clean[1], LEVEL]) - np.median(rows[clean[0], LEVEL]))
            if min(map(len, gaps)) >= 2:
                out["interval"] = float(np.log(np.median(gaps[1]) / np.median(gaps[0])))
        out["crowd_change"] = raw["crowd"][1] - raw["crowd"][0]
        out["share_change"] = raw["share"][1] - raw["share"][0]
        out["background_change"] = raw["background"][1] - raw["background"][0]
        return out


class MatchedTest:
    """Raptor events against their nearest placebo events, by person."""

    def __init__(self, raptors: list[dict], placebos: list[dict], key: str, seed: int = 0):
        self.rng = np.random.default_rng(seed)
        self.key = key
        raptors = [r for r in raptors if np.isfinite(r[key])]
        placebos = [p for p in placebos if np.isfinite(p[key])]
        self.sets = self.match(raptors, placebos)

    @staticmethod
    def covariates(row: dict) -> np.ndarray:
        return np.array([np.log(row["caws"]), np.log(row["onset"]), row["confidence"], row["level"], row["crowd"][0]])

    def match(self, raptors: list[dict], placebos: list[dict]) -> list[tuple[str, np.ndarray]]:
        pool = np.array([self.covariates(p) for p in placebos])
        scale = np.nanstd(pool, axis=0)
        free = np.ones(len(placebos), bool)
        sets = []
        for i in self.rng.permutation(len(raptors)):
            row = raptors[i]
            american = row["slug"] == "american-crow"
            allowed = free & np.array([(p["slug"] == "american-crow") == american and p["who"] != row["who"] for p in placebos])
            distance = np.nansum(((pool - self.covariates(row)) / scale) ** 2, axis=1)
            distance[~allowed] = np.inf
            chosen, people = [], set()
            for j in np.argsort(distance):
                if len(chosen) == MATCHES or not np.isfinite(distance[j]):
                    break
                if placebos[j]["who"] not in people:
                    chosen.append(j)
                    people.add(placebos[j]["who"])
            if len(chosen) < MATCHES:
                continue
            free[chosen] = False
            sets.append((row["who"], np.array([row[self.key]] + [placebos[j][self.key] for j in chosen])))
        return sets

    def run(self) -> dict:
        people = sorted({w for w, _ in self.sets})
        owner = np.array([people.index(w) for w, _ in self.sets])
        values = np.array([v for _, v in self.sets])
        weight = 1 / np.bincount(owner)[owner] / len(people)
        total = values.sum(1)
        gap = lambda chosen: chosen - (total - chosen) / MATCHES  # noqa: E731
        estimate = float(weight @ gap(values[:, 0]))
        picks = self.rng.integers(MATCHES + 1, size=(DRAWS, len(values)))
        null = gap(values[np.arange(len(values)), picks]) @ weight
        by_person = [np.flatnonzero(owner == k) for k in range(len(people))]
        boot = np.empty(DRAWS)
        for d in range(DRAWS):
            rows = np.concatenate([by_person[k] for k in self.rng.integers(len(people), size=len(people))])
            mates = values[rows[:, None], self.rng.integers(1, MATCHES + 1, size=(len(rows), MATCHES))].mean(1)
            boot[d] = np.sum((values[rows, 0] - mates) * weight[rows])
        return {"events": len(values), "people": len(people), "raptor": float(weight @ values[:, 0]),
                "placebo": float(weight @ values[:, 1:].mean(1)), "difference": estimate,
                "interval": np.percentile(boot, [2.5, 97.5]).tolist(),
                "p": float((1 + (np.abs(null) >= abs(estimate) - 1e-12).sum()) / (DRAWS + 1))}


def choose_settings():
    overlays = Overlays(0)
    report = []
    for estimator in Estimator.all():
        rows = Table("placebo", estimator, keep=lambda e: e["half"] == 0).rows
        people = {}
        for r in rows:
            people.setdefault(r["who"], []).append(r["change"])
        spread = float(np.var([np.mean(v) for v in people.values()], ddof=1))
        raptor, song = (overlays.artefact(estimator, k) for k in ("raptor", "placebo"))
        error = raptor["masking"]["mean"] ** 2 + song["masking"]["mean"] ** 2 + spread / EXPECTED_EVENTS
        report.append({"estimator": estimator.name, "error": error, "placebo_people": len(people),
                       "placebo_sd": spread ** 0.5, "placebo_mean": float(np.mean([np.mean(v) for v in people.values()])),
                       "raptor_overlay": raptor, "songbird_overlay": song})
    report.sort(key=lambda r: r["error"])
    best = report[0]
    effect = (norm.ppf(0.975) + norm.ppf(0.8)) * best["placebo_sd"]
    best["smallest_detectable"] = {str(n): float(effect * np.sqrt((1 + 1 / MATCHES) / n)) for n in (20, 30, 40, 60, 100)}
    (HERE / "settings.json").write_text(json.dumps({"chosen": best["estimator"], "candidates": report}, indent=1))
    for r in report:
        print(r["estimator"], *(round(x, 3) for x in (r["error"], r["placebo_sd"], r["placebo_mean"],
              r["raptor_overlay"]["masking"]["mean"], r["songbird_overlay"]["masking"]["mean"],
              r["raptor_overlay"]["whole"]["mean"], r["songbird_overlay"]["whole"]["mean"])))
    print(best["smallest_detectable"])


def holm(results: dict[str, dict]) -> None:
    worst = 0.0
    for i, (_, r) in enumerate(sorted(results.items(), key=lambda kv: kv[1]["p"])):
        worst = max(worst, min(1.0, r["p"] * (len(results) - i)))
        r["p_holm"] = worst


if __name__ == "__main__":
    command = sys.argv[1]
    if command == "measure":
        Measurer.all(sys.argv[2])
    elif command == "settings":
        choose_settings()
    elif command == "test":
        from outcome import main

        main()
