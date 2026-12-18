import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stretches as st  # isort: skip

import json


def entry(f, k, n, a, b):
    return {"file": f, "count": k, "repeats": n, "measure": {"first": a, "span": b}}


def test_within_file_weighting_and_conflicts():
    rows = [
        entry(0, 1, 105, 1, 1),
        entry(0, 2, 90, 2, 3),
        entry(0, 2, 80, 3, 2),
        entry(1, 1, 105, 10, 3),
        entry(1, 2, 70, 5, 4),
    ]
    keys = ["first", "span", "pre"]
    r = st.compare(rows, keys)
    assert r["comparisons"] == 3 and r["files"] == 2
    assert r["scores"]["first"] == 0.5 and r["scores"]["span"] == 1.0
    assert r["first_vs_span"] == {"files": 1, "conflicts": 1, "first_wins": 0}
    same = st.compare(rows, keys, "density_same")
    assert same["comparisons"] == 1 and same["scores"]["first"] == 1.0
    assert st.compare(rows, keys, "similar")["comparisons"] == 1
    assert st.compare(rows, keys, "background")["files"] == 0


def test_recorded_blocks_nonoverlap():
    for path in st.HERE.glob("blocks_*.json"):
        for k, rows in json.loads(path.read_text()).items():
            n, offset = st.GROUPS[k]
            ends = {}
            for r in rows:
                assert sum(r["freq"]) == n and r["count"] == len(r["freq"])
                assert r["repeats"] == sum(x * (x - 1) // 2 for x in r["freq"])
                assert ends.get(r["file"], offset) == r["start"]
                ends[r["file"]] = r["start"] + n
