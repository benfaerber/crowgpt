"""Could 0329 have found a real effect? Real alarm calls planted in raptor outings.

    crowgpt/.venv/bin/python experiments/0329-who-else-was-there/audit_power.py

Some call windows of every outing are swapped for hand-labelled ones. A touched
raptor outing gets mobbing or scolding windows from one labelled recording, any
other outing gets ordinary adult calls from one. The raptor labels are the
corrected ones, dealt again inside each observer, so only the planting is real.
"""

import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from concurrent.futures import ProcessPoolExecutor

import numpy as np
from audit import WORKERS, AlarmHead, Report, Run, Test
from audit_corpus import Corpus, Within, interval

ROUNDS = 100
PLANTS = ((0.0, 0.5), (1.0, 1.0), (1.0, 0.5), (1.0, 0.25), (0.5, 1.0), (0.5, 0.5), (0.25, 1.0), (0.25, 0.5), (0.1, 1.0))


class Planter:
    def __init__(self):
        self.corpus = Corpus()
        head = AlarmHead()
        self.head = head.model
        self.alarm = self.library(head, head.alarm)
        self.ordinary = self.library(head, ~head.alarm & ~head.young)
        windows = self.corpus.windows
        rows = np.flatnonzero(windows.is_call)
        rows = rows[np.argsort(self.corpus.row[rows], kind="stable")]
        self.own = np.split(rows, np.searchsorted(self.corpus.row[rows], np.arange(1, len(self.corpus.names))))

    @staticmethod
    def library(head: AlarmHead, keep: np.ndarray) -> list[np.ndarray]:
        return [head.windows[keep & (head.file == file)] for file in np.unique(head.file[keep])]

    def deal(self, subset: str, rng: np.random.Generator) -> Test:
        test = Test(self.corpus, subset, self.corpus.raptor.copy())
        people = self.corpus.observer[test.rows]
        for person in np.unique(people):
            own = test.rows[people == person]
            test.label[own] = test.label[rng.permutation(own)]
        return test

    def plant(self, test: Test, touched: float, share: float, rng: np.random.Generator) -> np.ndarray:
        sound = self.corpus.calls.copy()
        for row in test.rows:
            own = self.own[row]
            swapped = max(1, round(share * len(own)))
            alarmed = test.label[row] and rng.random() < touched
            shelf = self.alarm if alarmed else self.ordinary
            source = shelf[rng.integers(len(shelf))]
            kept = rng.permutation(own)[swapped:]
            new = source[rng.integers(len(source), size=swapped)]
            sound[row] = (self.corpus.windows.embedding[kept].sum(axis=0, dtype=np.float64) + new.sum(axis=0)) / len(own)
        return sound

    def round(self, subset: str, touched: float, share: float, seed: int) -> list[float]:
        rng = np.random.default_rng([seed, int(100 * touched), int(100 * share)])
        test = self.deal(subset, rng)
        sound = self.plant(test, touched, share, rng)
        calls, background = test.published(sound)[0], test.published(self.corpus.quiet)[0]
        found = interval(calls, 2000)
        clear = found["low"] > 0.5
        rows = test.rows
        ideal = Within.auc(self.head.decision_function(sound[rows]), test.label[rows], self.corpus.observer[rows]).mean()
        passed = clear and found["mean"] >= 0.58 and found["mean"] - background.mean() >= 0.03
        return [calls.mean(), ideal, clear, passed]


def start() -> None:
    global PLANTER
    PLANTER = Planter()


def job(task: tuple) -> list[float]:
    return PLANTER.round(*task)


def main() -> None:
    tasks = [(subset, *plant, seed) for subset in ("short", "complete") for plant in PLANTS for seed in range(ROUNDS)]
    run, rows = Run("0329 audit planted alarm calls", ["plant"]), []
    with run.stage("plant") as stage, ProcessPoolExecutor(WORKERS, initializer=start) as pool:
        for row in pool.map(job, tasks, chunksize=5):
            rows.append(row)
            if len(rows) % 10 == 0 or len(rows) == len(tasks):
                stage.update(len(rows), len(tasks))
    rows = np.array(rows, dtype=float).reshape(2, len(PLANTS), ROUNDS, 4)
    Report.save("power", {
        subset: [{"raptor_outings_touched": touched, "share_of_their_calls": share,
                  "mean_auc": round(float(cell[:, 0].mean()), 3), "auc_of_a_ready_made_alarm_score": round(float(cell[:, 1].mean()), 3),
                  "interval_clear_of_chance": round(float(cell[:, 2].mean()), 2), "planned_bar_met": round(float(cell[:, 3].mean()), 2)}
                 for (touched, share), cell in zip(PLANTS, part)]
        for subset, part in zip(("short", "complete"), rows)})


if __name__ == "__main__":
    main()
