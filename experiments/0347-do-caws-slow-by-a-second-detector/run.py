"""Caw timing within runs, read with 0326's call finder."""

import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "experiments" / "0345-regional-raspiness")]

from callmap import ARCHIVES, CallRecordings  # noqa: E402
from calls import FPS, CallFinder, Loudness  # noqa: E402
from measure import load  # noqa: E402

WORKERS = 10
TAIL = 1.0
GAPS = (0.6, 0.85, 1.1)
DRAWS = 4000


class Listener:
    finder = None

    @classmethod
    def start(cls):
        cls.finder = CallFinder()

    @classmethod
    def hear(cls, rid):
        y = load(rid, "calls")
        calls = cls.finder.find(Loudness(y))
        rows = [(c.start / FPS, c.stop / FPS, c.level) for c in calls]
        return rid, rows, len(y) / (FPS * 160)


class Runs:
    """The runs of one excerpt: calls with every silent gap under the limit, ended before the excerpt does."""

    def __init__(self, calls, seconds, gap):
        self.found = []
        current = []
        for call in calls:
            if current and call[0] - current[-1][1] >= gap:
                self._keep(current, seconds)
                current = []
            current.append(call)
        self._keep(current, seconds)

    def _keep(self, run, seconds):
        if len(run) >= 4 and run[-1][1] + TAIL <= seconds:
            self.found.append(np.array(run))


class Slowing:
    def __init__(self, heard, people, archives):
        self.heard, self.people, self.archives = heard, people, archives
        self.rng = np.random.default_rng(347)

    def runs(self, gap):
        out = []
        for rid, (calls, seconds) in self.heard.items():
            for run in Runs(calls, seconds, gap).found:
                out.append((rid, run))
        return out

    def share(self, runs, keep=lambda rid, run: True):
        by_person = {}
        for rid, run in runs:
            if not keep(rid, run):
                continue
            intervals = np.diff(run[:, 0])
            last, before = intervals[-1], intervals[-2]
            by_person.setdefault(self.people[rid], []).append((np.sign(last - before) + 1) / 2 if last != before else 0.5)
        scores = np.array([np.mean(v) for v in by_person.values()])
        differences = np.array(
            [
                np.mean([np.diff(run[:, 0])[-1] - np.diff(run[:, 0])[-2] for rid, run in runs if keep(rid, run) and self.people[rid] == p])
                for p in by_person
            ]
        )
        draws = self.rng.integers(0, len(scores), (DRAWS, len(scores)))
        low, high = np.percentile(scores[draws].mean(axis=1), [2.5, 97.5])
        return {
            "runs": int(sum(len(v) for v in by_person.values())),
            "recordists": len(scores),
            "share_last_longer": round(float(scores.mean()), 4),
            "low": round(float(low), 4),
            "high": round(float(high), 4),
            "mean_ms_longer": round(float(1000 * differences.mean()), 1),
        }

    def trajectory(self, runs):
        by_person = {}
        for rid, run in runs:
            if len(run) >= 6:
                by_person.setdefault(self.people[rid], []).append(np.diff(run[:, 0])[:5])
        means = np.array([np.mean(v, axis=0) for v in by_person.values()])
        steps = np.diff(means, axis=1).mean(axis=1)
        draws = self.rng.integers(0, len(steps), (DRAWS, len(steps)))
        low, high = np.percentile(steps[draws].mean(axis=1), [2.5, 97.5])
        return {
            "runs": int(sum(len(v) for v in by_person.values())),
            "recordists": len(means),
            "first_five_intervals_ms": [round(float(v), 0) for v in 1000 * means.mean(axis=0)],
            "ms_added_per_step": round(float(1000 * steps.mean()), 1),
            "low": round(float(1000 * low), 1),
            "high": round(float(1000 * high), 1),
        }

    def report(self):
        main = self.runs(0.85)
        out = {
            "last_against_previous": self.share(main),
            "first_five_intervals": self.trajectory(main),
            "last_call_at_least_as_loud": self.share(main, lambda rid, run: run[-1, 2] >= run[-2, 2]),
            "five_or_more_calls": self.share(main, lambda rid, run: len(run) >= 5),
            "by_archive": {a: self.share(main, lambda rid, run, a=a: self.archives[rid] == a) for a in ARCHIVES},
            "by_gap_rule": {str(g): self.share(self.runs(g)) for g in GAPS},
        }
        return out


def main():
    r = CallRecordings()
    ids = [int(i) for i in r.all.ids]
    people = dict(zip(ids, r.person))
    archives = dict(zip(ids, r.archive))
    heard = {}
    with Pool(WORKERS, initializer=Listener.start) as pool:
        for rid, calls, seconds in pool.imap_unordered(Listener.hear, ids, chunksize=16):
            heard[rid] = (calls, seconds)
    out = {"recordings": len(heard), "calls_found": int(sum(len(c) for c, _ in heard.values()))} | Slowing(heard, people, archives).report()
    (HERE / "results.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
