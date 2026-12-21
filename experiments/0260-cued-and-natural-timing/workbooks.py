"""Read-only typed import of call durations and onset timestamps."""

import hashlib
import json
import math
import os
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data"))
OUT = DATA / "experiments" / HERE.name
SHA = {
    "lab": "55ea221e49df9694e7232293a5d175e0bb516cca6b09f3f6363d6accca372441",
    "wild": "781c1d2001f481bc6878edcb585ff3436f467c7a6f9d737219b58c7bdf526396",
}
BASE = ["CallDuration", "SeqLength", "Position", "BirdID", "Sequence", "SeqNo1"]
WILD = [
    "WavFileName",
    "BirdID",
    "Database",
    "CallDuration",
    "DateTime",
    "SeqLength",
    "Position",
    "Sequence",
    "SeqNo1",
]


def read(tag):
    path = OUT / (tag + ".xlsx")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == SHA[tag]
    wb = load_workbook(path, read_only=True, data_only=False)
    assert wb.sheetnames == ["Sheet1"]
    sh = wb.active
    body = sh.iter_rows()
    head = [x.value for x in next(body)]
    wild = tag == "wild"
    assert head == (WILD if wild else BASE)
    codes = defaultdict(lambda: len(codes))
    db = defaultdict(lambda: len(db))
    g = []
    types = Counter()
    for row in body:
        types.update(x.data_type for x in row)
        assert not any(x.value is None or x.data_type in {"f", "e"} for x in row)
        r = {k: x.value for k, x in zip(head, row, strict=True)}
        assert all(type(r[k]) in (int, float) and math.isfinite(r[k]) for k in BASE)
        assert all(int(r[k]) == r[k] for k in BASE if k != "CallDuration")
        assert r["CallDuration"] > 0 and 1 <= r["Position"] <= r["SeqLength"]
        q = {
            "seq": int(r["Sequence"]),
            "bird": int(r["BirdID"]),
            "n": int(r["SeqLength"]),
            "dur": r["CallDuration"],
            "position": int(r["Position"]),
            "other": int(r["SeqNo1"]),
        }
        if wild:
            dt = r["DateTime"]
            assert isinstance(dt, datetime)
            q.update(
                file=codes[r["WavFileName"]],
                collection=db[r["Database"]],
                date=dt.date().toordinal(),
                ms=round((dt - datetime(1980, 1, 1)).total_seconds() * 1000),
            )
        g.append(q)
    assert len(g) == sh.max_row - 1 == (3147 if wild else 11997)
    description = {
        "source_hash": SHA[tag],
        "sheet": sh.title,
        "range": sh.calculate_dimension(),
        "rows": len(g),
        "columns": len(head),
        "types": types,
        "files": len(codes),
        "units": len({r["bird"] for r in g}),
        "sequences": len({r["seq"] for r in g}),
        "sum_seconds": math.fsum(r["dur"] for r in g),
    }
    wb.close()
    return g, description


def main():
    meta = {}
    for k in ("wild", "lab"):
        g, meta[k] = read(k)
        p = OUT / (k + ".json")
        p.write_text(json.dumps(g, allow_nan=False))
        h = json.loads(p.read_text())
        assert h == g and math.fsum(v["dur"] for v in h) == meta[k]["sum_seconds"]
        print(k, meta[k])
    (OUT / "checks.json").write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    main()
