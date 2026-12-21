"""Local audit of high-scoring American Crow rattle excerpts."""

import json
import sys

from transfer import HERE, OUT, files, readwindow, select, sf

sys.path.insert(0, str(HERE.parent / "0214-rattle-and-coo"))
from observe import display


def main():
    src = files()
    g, _ = select(json.loads((OUT / "events.json").read_text()))
    records = sorted(
        [(r, s) for r, s in g if s], key=lambda pair: -pair[1]["train"]["strength"]
    )
    seen = set()
    rows = []
    for r, s in records:
        if r["who"] in seen:
            continue
        seen.add(r["who"])
        with sf.SoundFile(src[r["id"]]["path"]) as f:
            y, _start = readwindow(f, s["time"])
        q = s["train"]
        a = max(0, q["first"] - 175)
        b = min(a + 2000, q["last"] + 600)
        rows.append(
            (
                f"A{len(rows) + 1:02}\n{q['n']} pulses\n{round(q['rate_ms'])} ms",
                y[a * 32 : b * 32],
            )
        )
    for i in range(0, len(rows), 6):
        display(rows[i : i + 6], OUT / f"audit{i // 6}.png")


if __name__ == "__main__":
    main()
