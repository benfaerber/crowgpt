"""Audit of 0344: rebuild 0326's table once and keep what the cached recordings leave out.

The cache 0331 wrote holds pitch before and after conditions are removed, but not
the conditions themselves, nor the day, the file format, or which stranger each
borrowed call came from. This writes them beside the experiment's own cache so the
other audit scripts can ask what was removed.
"""

import pickle
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from pitchmap import OUT, ROOT, PitchRecordings  # noqa: E402  isort: skip

from places import WholeMap  # noqa: E402

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

KEPT = OUT / "audit" / "conditions.pkl"
PITCH = 2
BANDS = 18


def names():
    plain = [f"bed band {n + 1}" for n in range(BANDS)] + ["noise floor", "loudness over noise"]
    season = ["season sin 1", "season cos 1", "season sin 2", "season cos 2"]
    hour = ["hour known", "hour sin", "hour cos"]
    kinds = ["format mp3", "format m4a", "format wav"]
    return plain + season + hour + kinds + [f"{n} squared" for n in plain]


def twins(table, n):
    """The pitch of each borrowed call in this recording's background, and in its own."""
    heard, own, donor = (np.full(len(table.items), np.nan) for _ in range(3))
    for i, item in enumerate(table.items):
        if len(item["twins"]) > n:
            twin = item["twins"][n]
            heard[i] = np.nanmedian(twin["measures"][:, PITCH])
            own[i] = np.nanmedian(twin["truth"][:, PITCH])
            donor[i] = twin["donor"]
    return {"heard": heard, "own": own, "donor": donor}


def main():
    run = Run("0344 audit, conditions table", ["table", "save"])
    with run.stage("table"):
        cached = PitchRecordings()
        table = WholeMap()
        if not (np.array([r.id for r in table.rows]) == cached.all.ids).all():
            raise ValueError("0326's table no longer lines up with the cached recordings")
        if not (table.archive == cached.archive).all() or not (table.person == cached.all.person).all():
            raise ValueError("archive or person differs from the cache")
    with run.stage("save"):
        columns = names()
        assert table.conditions.shape[1] == len(columns), table.conditions.shape
        found = {
            "ids": cached.all.ids,
            "columns": columns,
            "conditions": table.conditions,
            "format": table.format,
            "day": table.day,
            "month": np.array([r.day.month for r in table.rows]),
            "year": np.array([r.day.year for r in table.rows]),
            "hour": np.array([np.nan if r.hour is None else r.hour for r in table.rows]),
            "calls_measured": np.array([len(m["measures"]) for m in table.items]),
            "twins": [twins(table, n) for n in range(3)],
            "counts": table.counts,
        }
        KEPT.parent.mkdir(parents=True, exist_ok=True)
        KEPT.write_bytes(pickle.dumps(found))
    print(table.counts, table.conditions.shape)


if __name__ == "__main__":
    main()
