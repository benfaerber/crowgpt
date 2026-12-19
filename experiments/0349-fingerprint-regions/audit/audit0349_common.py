"""The audit's own view of 0349's recordings: everything loaded once through `Heard`, kept as plain arrays."""

import os
import pickle
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
ROOT = STUDY.parents[1]
SCRATCH = Path(os.environ.get("AUDIT0349_SCRATCH", Path(tempfile.gettempdir()) / "audit0349"))
CACHE = SCRATCH / "audit0349_rows.pkl"
EMBEDDED_CALLS = 3


class Rows:
    """One row per recording of 0349, with what the audit needs beside the fingerprint."""

    FIELDS = (
        "ids heard gaps twin_heard twin_donor measures raw conditions person state archive side piece "
        "lat lng day month year hour format account name snr calls_measured seconds gap_seconds isolated events "
        "crow gap_crow span_frames span_snr sha twin_measured file_seconds"
    ).split()

    def __init__(self):
        if not CACHE.exists():
            SCRATCH.mkdir(parents=True, exist_ok=True)
            CACHE.write_bytes(pickle.dumps(self._read()))
        for name, value in pickle.loads(CACHE.read_bytes()).items():
            setattr(self, name, value)

    @staticmethod
    def _read():
        sys.path.insert(0, str(STUDY))
        from fingerprints import Heard  # noqa: E402

        from measure import EMBEDDED, extracted, stored  # noqa: E402

        c = Heard()
        table, cut, heard = c.table, extracted(), stored(EMBEDDED)
        rows = table.rows
        spans = Rows._spans(rows)
        return {
            "ids": np.array([r.id for r in rows]),
            "heard": c.heard,
            "gaps": c.gaps,
            "twin_heard": c.twin_heard,
            "twin_donor": c.twin_donor,
            "twin_measured": c.twin_measured,
            "measures": c.measures,
            "raw": c.raw,
            "conditions": c.conditions,
            "person": c.person,
            "state": c.state,
            "archive": c.archive,
            "side": c.side,
            "piece": c.piece,
            "lat": table.lat,
            "lng": table.lng,
            "day": table.day,
            "month": np.array([r.day.month for r in rows]),
            "year": np.array([r.day.year for r in rows]),
            "hour": np.array([np.nan if r.hour is None else r.hour for r in rows]),
            "format": table.format,
            "account": np.array([r.account for r in rows]),
            "name": np.array([r.name for r in rows]),
            "snr": np.array([m["snr"] for m in table.items]),
            "calls_measured": np.array([len(m["measures"]) for m in table.items]),
            "seconds": np.array([cut[r.id]["seconds"] for r in rows]),
            "gap_seconds": np.array([cut[r.id]["gap_seconds"] for r in rows]),
            "isolated": np.array([cut[r.id]["isolated"] for r in rows]),
            "events": np.array([cut[r.id]["events"] for r in rows]),
            "sha": np.array([cut[r.id]["sha"] for r in rows]),
            "crow": np.array([heard.get(r.id, {}).get("crow", np.nan) for r in rows]),
            "gap_crow": np.array([heard.get(r.id, {}).get("gap_crow", np.nan) for r in rows]),
            "span_frames": spans["frames"],
            "span_snr": spans["snr"],
            "file_seconds": np.array([cut[r.id]["seconds"] for r in rows]),
        }

    @staticmethod
    def _spans(rows):
        """The three clearest calls of each excerpt as 0326 would pick them: how long each cut is, and how far above the floor."""
        from concurrent.futures import ProcessPoolExecutor

        from measure import extracted

        cut = extracted()
        jobs = [(r.id, cut[r.id]["peaks"]) for r in rows]
        with ProcessPoolExecutor(8) as pool:
            found = list(pool.map(_span_of, jobs, chunksize=64))
        frames = np.full((len(rows), EMBEDDED_CALLS), np.nan)
        snr = np.full((len(rows), EMBEDDED_CALLS), np.nan)
        for i, (f, s) in enumerate(found):
            frames[i, : len(f)] = f
            snr[i, : len(s)] = s
        return {"frames": frames, "snr": snr}


FINDER = None


def _span_of(job):
    """Re-find the calls of one excerpt exactly as `measure.Excerpt` does; return the embedded calls' lengths in frames and their snr."""
    global FINDER
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    from calls import CallFinder
    from measure import Excerpt, load

    FINDER = FINDER or CallFinder()
    rid, peaks = job
    excerpt = Excerpt(load(rid, "calls"), peaks, FINDER)
    best = sorted(excerpt.calls, key=lambda c: -c.snr)[:EMBEDDED_CALLS]
    return [c.stop - c.start for c in best], [c.snr for c in best]


if __name__ == "__main__":
    rows = Rows()
    print({name: getattr(rows, name).shape for name in Rows.FIELDS})
