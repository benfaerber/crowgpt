"""Part E of the audit: the README's later checks and the slope, recomputed with the audit's own code."""

import json
from collections import defaultdict

import numpy as np
from audit_core import AUDIT, AuditContrast, AuditLists, AuditSample

INLAND = ("Ohio", "Kentucky", "Indiana", "West Virginia")
DRAWS = 4000


class LaterChecks:
    def __init__(self):
        self.sample = s = AuditSample()
        self.lists = AuditLists(s)
        self.contrast = AuditContrast(s)

    def stricter_clear(self):
        s, out = self.sample, {}
        for fewest in (10, 20, 40):
            clear = self.lists.kind_of_recordings(fewest) == "clear"
            out[f"{fewest} or more complete lists"] = {
                "clear_hexagons_in_the_patch": len(set(s.cell_key[s.patch & clear])),
                "contrast": self.contrast.patch_gap(s.pitch, clear),
            }
        return out

    def inland(self):
        s = self.sample
        here = s.patch & np.isin(s.state, INLAND)
        return {a: self.contrast.gap(s.pitch, here, s.around, archive=a) for a in ("A", "B", "both")}

    def slope(self):
        """Semitones per unit share of a hexagon's complete lists naming a Fish Crow, across the patch's people."""
        s, tally = self.sample, self.lists.tally()
        share = np.array(
            [
                tally[c]["complete_naming"] / tally[c]["complete"] if c in tally and tally[c]["complete"] >= 10 else np.nan
                for c in s.cells
            ]
        )
        by_place = defaultdict(list)
        for i in np.flatnonzero(s.patch & np.isfinite(s.pitch) & np.isfinite(share)):
            by_place[s.person[i], s.cell_key[i]].append((share[i], s.pitch[i]))
        by_person = defaultdict(list)
        for (person, _), found in by_place.items():
            by_person[person].append(np.mean(found, 0))
        points = np.array([np.mean(found, 0) for found in by_person.values()])
        rng = np.random.default_rng(20261218)
        draws = [np.polyfit(*points[rng.integers(0, len(points), len(points))].T, 1)[0] for _ in range(DRAWS)]
        low, high = np.percentile(draws, [2.5, 97.5])
        spread = np.percentile(points[:, 0], [10, 90])
        return {
            "people": len(points),
            "semitones_per_unit_share": [round(float(v), 2) for v in (np.polyfit(*points.T, 1)[0], low, high)],
            "share_10th_to_90th": [round(float(v), 3) for v in spread],
            "semitones_across_that_range": [round(float(v * (spread[1] - spread[0])), 2) for v in (low, high)],
        }


if __name__ == "__main__":
    checks = LaterChecks()
    found = {"stricter_clear": checks.stricter_clear(), "inland_states_against_everything_around": checks.inland(), "slope": checks.slope()}
    (AUDIT / "audit_laterchecks.json").write_text(json.dumps(found, indent=1) + "\n")
    print(json.dumps(found, indent=1))
