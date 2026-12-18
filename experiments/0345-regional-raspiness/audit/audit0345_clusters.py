"""Claim 2 with wider nets: the place contrasts with tiles drawn again in place of people."""

import json
from collections import Counter, defaultdict

import numpy as np
from audit0345_data import ARCHIVES, HERE, AuditRows

DRAWS = 4000


class TileGap:
    """People's averages in one place minus another, whole tiles of people drawn again."""

    def __init__(self, rows, values, here, there, keep):
        person, cell = rows.person[keep], rows.cell[keep]
        values, here, there = values[keep], here[keep], there[keep]
        people, who = np.unique(person, return_inverse=True)
        tally = defaultdict(Counter)
        for p, (q, s) in zip(who, cell):
            tally[p][f"{q // 2}:{s // 2}"] += 1
        home = np.array([max(sorted(tally[p]), key=tally[p].get) for p in range(len(people))])
        self.tiles, self.tile = np.unique(home, return_inverse=True)
        self.sides = [self._means(who, values, mask, len(people)) for mask in (here, there)]

    @staticmethod
    def _means(who, values, mask, count):
        seen = np.bincount(who[mask], minlength=count)
        return np.where(seen > 0, np.bincount(who[mask], values[mask], count) / np.maximum(seen, 1), np.nan)

    def report(self):
        count = len(self.tiles)
        sums = [np.bincount(self.tile, np.nan_to_num(s), count) for s in self.sides]
        seen = [np.bincount(self.tile, np.isfinite(s), count) for s in self.sides]
        pick = np.random.default_rng(5).integers(0, count, (DRAWS, count))
        with np.errstate(all="ignore"):
            draws = sums[0][pick].sum(1) / seen[0][pick].sum(1) - sums[1][pick].sum(1) / seen[1][pick].sum(1)
        gap = sums[0].sum() / seen[0].sum() - sums[1].sum() / seen[1].sum()
        low, high = np.nanpercentile(draws, [2.5, 97.5])
        return {
            "tiles": [int((s > 0).sum()) for s in seen],
            "gap": round(float(gap), 3),
            "low": round(float(low), 3),
            "high": round(float(high), 3),
        }


def main():
    rows = AuditRows()
    found = {}
    for name, (here, there) in rows.planned_pairs().items():
        found[name] = {}
        for archive in ARCHIVES + ("both",):
            keep = np.ones(len(rows), bool) if archive == "both" else rows.archive == archive
            found[name][archive] = TileGap(rows, rows.harmonic, here, there, keep).report()
    (HERE / "audit0345_clusters.json").write_text(json.dumps(found, indent=1) + "\n")
    for name, gaps in found.items():
        print(name, " | ".join(f"{a} {g['gap']:+.2f} ({g['low']:+.2f} to {g['high']:+.2f}) tiles={g['tiles']}" for a, g in gaps.items()))


if __name__ == "__main__":
    main()
