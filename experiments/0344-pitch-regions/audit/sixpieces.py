"""Audit of 0344: the six-piece table recomputed from map-6.json and the cached recordings, sharing no code with the experiment.

A voice is one person's average in one hexagon; a hexagon with fewer than three
people takes the piece of the nearest hexagon that has three. Each piece is set
against the pieces it touches (hexagons within two steps), one average per person,
people drawn again for the interval.
"""

import json
from pathlib import Path

import numpy as np
from recompute import Cached, PeopleGap

HERE = Path(__file__).resolve().parent
HEX_KM = 105
SETTLED = 0.8
NAMES = [
    "Pacific Northwest coast", "The West", "The broad East",
    "Appalachia and the mid-Atlantic", "Quebec to Nova Scotia", "Florida",
]


class DrawnMap:
    """The hexagons of a committed map and the piece each belongs to."""

    def __init__(self, path):
        hexagons = json.loads(path.read_text())["hexagons"]
        self.cells = np.array([(h["q"], h["r"]) for h in hexagons])
        self.piece = np.array([h["group"] for h in hexagons])
        self.settled = np.array([h["settled"] for h in hexagons])
        self.people = np.array([h["people"] for h in hexagons])
        self.centres = self.centre(self.cells)

    @staticmethod
    def centre(cells):
        q, r = cells[:, 0], cells[:, 1]
        return np.stack([HEX_KM * np.sqrt(3) * (q + r / 2), HEX_KM * 1.5 * r], 1)

    def piece_of(self, cells):
        found, back = np.unique(cells, axis=0, return_inverse=True)
        gap = self.centre(found)[:, None] - self.centres[None]
        return self.piece[np.hypot(gap[..., 0], gap[..., 1]).argmin(1)][back]

    def touching(self):
        dq = self.cells[:, None, 0] - self.cells[None, :, 0]
        dr = self.cells[:, None, 1] - self.cells[None, :, 1]
        near = (np.abs(dq) + np.abs(dr) + np.abs(dq + dr)) // 2 <= 2
        pairs = {(int(a), int(b)) for a, b in zip(self.piece[np.nonzero(near)[0]], self.piece[np.nonzero(near)[1]])}
        return {g: sorted(b for a, b in pairs if a == g and b != g) for g in range(self.piece.max() + 1)}

    def settled_share(self, piece, bar=SETTLED):
        return float((self.settled[self.piece == piece] >= bar).mean())


class Voices:
    """One average per person and hexagon, from the recordings kept."""

    def __init__(self, person, cell, values):
        keys = np.array([f"{p}|{q}|{r}" for p, (q, r) in zip(person, cell)])
        names, where = np.unique(keys, return_inverse=True)
        self.values = np.bincount(where, values, len(names)) / np.bincount(where, minlength=len(names))
        first = np.unique(where, return_index=True)[1]
        self.person, self.cell = person[first], cell[first]


def main():
    r, drawn = Cached(), DrawnMap(HERE.parent / "map-6.json")
    touching = drawn.touching()
    out = {}
    for piece, name in enumerate(NAMES):
        row = {
            "touches": touching[piece],
            "hexagons": int((drawn.piece == piece).sum()),
            "settled_share": round(drawn.settled_share(piece), 3),
            "hexagons_settled_between_0.75_and_0.85": int(
                ((drawn.settled[drawn.piece == piece] >= 0.75) & (drawn.settled[drawn.piece == piece] < 0.85)).sum()
            ),
        }
        for archive in ("A", "B", "both"):
            keep = np.ones(len(r.person), bool) if archive == "both" else r.archive == archive
            voices = Voices(r.person[keep], r.cell[keep], r.pitch[keep])
            mine = drawn.piece_of(voices.cell)
            here, there = mine == piece, np.isin(mine, touching[piece])
            row[archive] = PeopleGap(voices.person, voices.values, here, there).report()
        out[name] = row
        print(
            f"{name:34s} settled {row['settled_share']:.3f}  "
            + "  ".join(
                f"{a} {row[a]['gap']:+.2f} ({row[a]['low']:+.2f} to {row[a]['high']:+.2f}) n={row[a]['people']}"
                for a in ("A", "B", "both")
            )
        )
    (HERE / "sixpieces.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
