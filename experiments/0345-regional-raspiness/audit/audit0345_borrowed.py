"""Test 3 again, and a direct reading of the backgrounds: how much does each recording's bed cost a stranger's call?"""

import json

import numpy as np
from audit0345_data import ARCHIVES, HARMONIC, HERE, AuditRows, by_archive, show
from audit0345_recompute import PersonPlaces, TransferSkill
from measure import MEASURED, stored

SETS = 3


class Borrowed:
    def __init__(self):
        self.rows = rows = AuditRows()
        done = stored(MEASURED)
        self.as_measured = np.stack([self._twins(done[int(i)], "measures") for i in rows.ids])
        self.before = np.stack([self._twins(done[int(i)], "truth") for i in rows.ids])
        self.cost = self.as_measured - self.before
        self.removed = np.stack([twin[:, HARMONIC] for twin in rows.borrowed], 1)

    @staticmethod
    def _twins(item, key):
        found = [np.nanmedian(twin[key], 0)[HARMONIC] for twin in item["twins"][:SETS]]
        return np.array(found + [np.nan] * (SETS - len(found)))

    def places(self, values):
        r = self.rows
        return {name: by_archive(r, values, here, there) for name, (here, there) in r.planned_pairs().items()}

    def across(self, values):
        r, out = self.rows, {}
        have = np.isfinite(values)
        for fit, held in (ARCHIVES, ARCHIVES[::-1]):
            a, b = have & (r.archive == fit), have & r.only_in(held)
            inside = PersonPlaces(r.person[a], r.cell[a], values[a])
            outside = PersonPlaces(r.person[b], r.cell[b], values[b])
            out[f"drawn from {fit}, scored on {held}"] = TransferSkill(inside, outside).report()["skill"]
        return out

    def report(self):
        out = {}
        for n in range(SETS):
            out[f"set {n + 1}"] = {
                "conditions_removed": {
                    "across_archives": self.across(self.removed[:, n]),
                    "places": self.places(self.removed[:, n]),
                },
                "as_measured": {"places": self.places(self.as_measured[:, n])},
                "cost_of_the_bed": {"places": self.places(self.cost[:, n])},
            }
        every = np.nanmean(self.cost, 1)
        out["cost_of_the_bed_three_sets_averaged"] = {
            "average_db": round(float(np.nanmean(every)), 2),
            "across_archives": self.across(every),
            "places": self.places(every),
        }
        return out


def main():
    found = Borrowed().report()
    (HERE / "audit0345_borrowed.json").write_text(json.dumps(found, indent=1) + "\n")
    for name, part in found.items():
        if name.startswith("set"):
            print("##", name, "conditions removed", part["conditions_removed"]["across_archives"])
            for kind in ("conditions_removed", "as_measured", "cost_of_the_bed"):
                for place, gap in part[kind]["places"].items():
                    show(f"{kind} / {place}", gap)
        else:
            print("##", name, part["average_db"], part["across_archives"])
            for place, gap in part["places"].items():
                show(place, gap)


if __name__ == "__main__":
    main()
