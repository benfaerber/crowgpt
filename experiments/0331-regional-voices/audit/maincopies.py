"""Main-archive files filed by two people that are the same sound, found with the audit's own matcher.

Compares every pair of measured files from different people that were filed
within 5 km of each other, or within 50 km and two days.
"""

import pickle
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from crowtable import ROOT, SCRATCH, MainTable, km
from tracecopies import TRACES, Likeness, load_traces

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

WORKERS = 8
TARGET = SCRATCH / "main-copies.pkl"


def score(pairs):
    return [(a, b, Likeness.of(TRACES[a], TRACES[b])) for a, b in pairs]


class NearPairs:
    def __init__(self, table, near_km=5, wide_km=50, days=2):
        self.pairs = []
        order = np.argsort(table.lat)
        lat, lng, day = table.lat[order], table.lng[order], table.day[order]
        ids, person = table.ids[order], table.person[order]
        reach = wide_km / 111.0
        for i in range(len(order)):
            stop = np.searchsorted(lat, lat[i] + reach, "right")
            others = np.arange(i + 1, stop)
            if not len(others):
                continue
            away = km(lat[i], lng[i], lat[others], lng[others])
            close = (away < near_km) | ((away < wide_km) & (np.abs(day[others] - day[i]) <= days))
            for j in others[close & (person[others] != person[i])]:
                self.pairs.append((int(min(ids[i], ids[j])), int(max(ids[i], ids[j]))))


def stored():
    return pickle.loads(TARGET.read_bytes())


def later_of_each_pair(threshold):
    """The later-numbered file of every pair at or above a likeness."""
    return {b for a, b, value in stored() if value >= threshold}


def main():
    SCRATCH.mkdir(parents=True, exist_ok=True)
    pairs = NearPairs(MainTable()).pairs
    chunks = [pairs[i : i + 500] for i in range(0, len(pairs), 500)]
    out = []
    with (
        Run("0331 audit: copies among main files", ["compare"]).stage("compare") as stage,
        ProcessPoolExecutor(WORKERS, initializer=load_traces) as pool,
    ):
        for n, found in enumerate(pool.map(score, chunks), 1):
            out += found
            stage.update(n, len(chunks))
    TARGET.write_bytes(pickle.dumps(out))
    values = np.array([v for _, _, v in out])
    print(len(out), "near pairs;", {t: int((values >= t).sum()) for t in (0.5, 0.7, 0.8, 0.9)})


if __name__ == "__main__":
    main()
