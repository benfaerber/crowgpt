"""Look for Xeno-canto files that are the same sound as a main-archive file, wherever and whenever filed.

The experiment compared loudness traces only for files filed nearby. This
compares every outsider file with every main-archive file, using stretches
from the start, middle and end of each trace so a trimmed copy still matches.
Traces are compared as change from one 10 ms frame to the next: on the levels
themselves any two files with one loud burst look alike (5,419 of 2 million
pairs scored 0.9 or more, nearly all of them thousands of kilometres apart).
"""

import json
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from crowtable import OUTSIDE, ROOT, SCRATCH, People, Rows, cached, km

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

WORKERS = 8
STRETCH = 2000
SHORTEST = 250
STANDS_OUT = 0.2


class Stretch:
    """One stretch of a loudness trace, slid along another trace."""

    def __init__(self, values):
        values = np.asarray(values, "f8")
        self.size = len(values)
        self.values = (values - values.mean()) / (values.std() + 1e-9)

    def best_fit(self, other):
        """The highest correlation of this stretch with any equally long part of the other trace."""
        other = np.asarray(other, "f8")
        if self.size < SHORTEST or len(other) < self.size:
            return 0.0
        width = int(2 ** np.ceil(np.log2(len(other) + self.size)))
        product = np.fft.irfft(np.fft.rfft(other, width) * np.conj(np.fft.rfft(self.values, width)), width)
        product = product[: len(other) - self.size + 1]
        running = np.concatenate([[0.0], np.cumsum(other)])
        squares = np.concatenate([[0.0], np.cumsum(other**2)])
        mean = (running[self.size :] - running[: -self.size]) / self.size
        variance = (squares[self.size :] - squares[: -self.size]) / self.size - mean**2
        return float(np.max(product / (self.size * np.sqrt(np.maximum(variance, 1e-6)))))


class Likeness:
    """How alike two traces are: the best fit of any stretch of either inside the other."""

    @staticmethod
    def changes(trace):
        return np.diff(np.asarray(trace, "f8"))

    @staticmethod
    def stretches(trace):
        if len(trace) <= STRETCH:
            return [Stretch(trace)]
        middle = (len(trace) - STRETCH) // 2
        return [Stretch(trace[:STRETCH]), Stretch(trace[middle : middle + STRETCH]), Stretch(trace[-STRETCH:])]

    @classmethod
    def of(cls, a, b):
        a, b = cls.changes(a), cls.changes(b)
        return max(
            max(s.best_fit(b) for s in cls.stretches(a)),
            max(s.best_fit(a) for s in cls.stretches(b)),
        )


TRACES = {}


def load_traces():
    for rid, row in cached("parts").items():
        if "trace" in row:
            TRACES[rid] = row["trace"]


def against_all(job):
    mine, others = job
    return mine, [(other, Likeness.of(TRACES[mine], TRACES[other])) for other in others]


class CopySearch:
    """Every measured outsider file against every main-archive file with a trace."""

    def __init__(self):
        source = Rows()
        people = People(source.rows)
        parts, done = cached("parts"), cached("measured")
        archives = {}
        for r in source.rows:
            archives.setdefault(people.of[r["id"]], set()).add(r["archive"])
        self.rows = {r["id"]: r for r in source.rows}
        self.mine = [
            r["id"]
            for r in source.rows
            if r["archive"] == OUTSIDE
            and archives[people.of[r["id"]]] == {OUTSIDE}
            and not done.get(r["id"], {"refused": True})["refused"]
        ]
        self.others = [r["id"] for r in source.rows if r["archive"] != OUTSIDE and "trace" in parts.get(r["id"], ())]
        self.sha = {i: parts[i]["sha"] for i in self.mine + self.others}

    def run(self):
        found = {}
        with (
            Run("0331 audit: copy search", ["compare"]).stage("compare") as stage,
            ProcessPoolExecutor(WORKERS, initializer=load_traces) as pool,
        ):
            jobs = [(i, self.others) for i in self.mine]
            for n, (mine, scores) in enumerate(pool.map(against_all, jobs), 1):
                found[mine] = scores
                stage.update(n, len(jobs))
        return found

    def report(self, found):
        """A file is called a copy when its best match stands far above what that file scores by chance.

        Some files (gated or noise-reduced ones) score high against thousands
        of unrelated files, so each file is judged against its own scores.
        """
        every = np.array([s for scores in found.values() for _, s in scores])
        pairs, margins = [], []
        for mine, scores in found.items():
            values = np.array([s for _, s in scores])
            best = int(values.argmax())
            margin = float(values[best] - np.percentile(values, 99.9))
            margins.append(margin)
            same = [other for other, _ in scores if self.sha[other] == self.sha[mine]]
            if margin >= STANDS_OUT or same:
                other = scores[best][0]
                a, b = self.rows[mine], self.rows[other]
                pairs.append(
                    {
                        "outsider": mine,
                        "main": other,
                        "likeness": round(float(values[best]), 3),
                        "above_its_own_chance_level": round(margin, 3),
                        "same_decoded_sound": bool(same),
                        "km_apart": round(float(km(a["lat"], a["lng"], b["lat"], b["lng"])), 1),
                        "days_apart": abs((a["day"] - b["day"]).days),
                    }
                )
        margins = np.sort(margins)[::-1]
        return {
            "outsider_files": len(self.mine),
            "main_files": len(self.others),
            "pairs_compared": int(len(every)),
            "likeness_percentiles_over_all_pairs": {
                str(q): round(float(np.percentile(every, q)), 3) for q in (50, 99, 99.9, 99.99)
            },
            "copies": sorted(pairs, key=lambda p: -p["likeness"]),
            "largest_margin_among_the_rest": round(float(margins[len(pairs)]), 3),
        }


def main():
    SCRATCH.mkdir(parents=True, exist_ok=True)
    search, target = CopySearch(), SCRATCH / "copy-search.pkl"
    if not target.exists():
        target.write_bytes(pickle.dumps(search.run()))
    report = search.report(pickle.loads(target.read_bytes()))
    (Path(__file__).parent / "copies.json").write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
