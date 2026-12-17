"""What was read off the strips, and which moments it verifies.

Marks are typed one line a strip into `marks-*.txt`, in the order
`sheet answer time how before lure newcomer note`:

    answer    y a bird arrives and stays in view beside one already there
              n nothing arrives, u cannot tell, c the camera brought it in
              x something else (the birds were already in flight, a departure)
    time      the stamp of the first frame in which the newcomer is down
              (or, for a bird that never lands, first in view to stay)
    how       flew, walked, or - when unclear
    before    birds in view in the frames before
    lure      1 when a person, a hand or put-out food is in view
    newcomer  crow, other, or ? when too small or blurred to say

    python3 experiments/0323-someone-arrives/marks.py freeze
"""

from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter

from moments import HERE, OUT_DIR

HALF_STEP_S = {"arrivals": 0.2, "raptors": 0.5}


class Marks:
    LABELS = HERE / "labels.json"

    def __init__(self):
        self.labels = json.loads(self.LABELS.read_text())

    @staticmethod
    def read(name: str) -> dict[str, dict]:
        rows = {}
        for line in (OUT_DIR / f"marks-{name}.txt").read_text().splitlines():
            if not line.strip():
                continue
            sheet, answer, time, how, before, lure, newcomer, *note = line.split()
            rows[sheet] = {"answer": answer, "t": None if time == "-" else float(time), "how": how,
                           "before": None if before == "-" else int(before), "lure": lure == "1",
                           "newcomer": newcomer, "note": " ".join(note)}
        return rows

    @classmethod
    def freeze(cls):
        labels = {}
        for name in ("arrivals", "raptors"):
            key = {row["sheet"]: row for row in json.loads((OUT_DIR / f"sheet_key-{name}.json").read_text())}
            marks = cls.read(name)
            missing = sorted(set(key) - set(marks))
            if missing:
                raise SystemExit(f"{len(missing)} {name} without a mark: {missing[:10]}")
            labels[name] = [{**{k: key[sheet][k] for k in ("sheet", "key", "uploader", "kind", "t", "seconds")},
                             "mark": marks[sheet]} for sheet in sorted(key)]
        cls.LABELS.write_text(json.dumps(labels, indent=1) + "\n")
        (HERE / "events.json").write_text(json.dumps(cls().events(), indent=1) + "\n")
        print(hashlib.sha256(cls.LABELS.read_bytes()).hexdigest(), cls().summary())

    def events(self) -> list[dict]:
        found = []
        for name, kind in (("arrivals", "arrival"), ("raptors", "raptor")):
            for row in self.labels[name]:
                mark = row["mark"]
                if not self.verified(row) or row["kind"] == "pretend":
                    continue
                found.append({"key": row["key"], "uploader": row["uploader"], "seconds": row["seconds"], "kind": kind,
                              "sheet": row["sheet"], "t": round(mark["t"] - HALF_STEP_S[name], 2), "how": mark["how"],
                              "before": mark["before"] or 0, "lure": mark["lure"], "newcomer": mark["newcomer"]})
        return found

    def spoiled(self) -> set[tuple[str, float]]:
        """Quiet moments on which the eye found something arriving after all."""
        return {(row["key"], row["t"]) for row in self.labels["arrivals"]
                if row["kind"] == "pretend" and row["mark"]["answer"] == "y"}

    @staticmethod
    def verified(row: dict) -> bool:
        mark = row["mark"]
        if mark["answer"] != "y" or mark["t"] is None:
            return False
        return row["kind"] == "raptor" or (mark["newcomer"] != "other" and (mark["before"] or 0) >= 1)

    def summary(self) -> dict:
        out = {}
        for name in ("arrivals", "raptors"):
            for kind in {row["kind"] for row in self.labels[name]}:
                of = [row for row in self.labels[name] if row["kind"] == kind]
                out[kind] = {"strips": len(of), "verified": sum(self.verified(row) for row in of),
                             "answers": dict(Counter(row["mark"]["answer"] for row in of))}
        return out


if __name__ == "__main__" and sys.argv[1:] == ["freeze"]:
    Marks.freeze()
