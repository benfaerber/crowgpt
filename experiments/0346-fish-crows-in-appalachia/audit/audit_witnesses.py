"""Part C of the audit: is BirdNET a second witness to where Fish Crows are, or the same one?

Every stored detection in an American Crow recording of the two archives was made with BirdNET's occurrence
filter on, so a Fish Crow can only be named where that filter expects one. The table splits the README's
"clear hexagons around the patch" into the two Florida hexagons and the rest.
"""

import json
import sys
from collections import defaultdict

from audit_core import AUDIT, ROOT, AuditLists, AuditSample, database

sys.path.insert(0, str(ROOT / "experiments" / "0326-do-neighbours-sound-alike"))

from catalogue import Catalogue  # noqa: E402

FLORIDA = {(12, -8), (13, -8)}
SURE, REFUSED, FAINT = 0.5, 0.25, 0.1


class Witnesses:
    def __init__(self):
        self.sample = AuditSample()
        self.kinds = AuditLists(self.sample).kinds()
        self.filtered, self.fish, self.american = defaultdict(int), defaultdict(float), defaultdict(float)
        query = """select d.recording_id, d.location_filtered, d.species, max(d.confidence) from detections d
                   join recordings r on r.id = d.recording_id where r.slug = 'american-crow' group by 1, 2, 3"""
        db = database()
        for rid, filtered, species, confidence in db.execute(query):
            self.filtered[rid] = max(self.filtered[rid], filtered)
            if species == "Fish Crow":
                self.fish[rid] = max(self.fish[rid], confidence)
            if species == "American Crow":
                self.american[rid] = max(self.american[rid], confidence)
        db.close()

    def table(self):
        s = self.sample
        tally = defaultdict(lambda: {"recordings": 0, "occurrence_filter_on": 0, "refused_for_a_fish_crow": 0, "any_fish_crow": 0})
        for r in Catalogue().recordings:
            if r.archive not in "AB" or self.american[r.id] < SURE:
                continue
            cell = s.hexes.cell(*s.albers.forward(r.lat, r.lng))
            piece = s.pieces.of(cell)
            if piece not in (2, 3, 5):
                continue
            kind = "clear, Florida" if cell in FLORIDA else self.kinds.get(cell, "unknown")
            row = tally[f"{'patch' if piece == 3 else 'around'}, {kind}"]
            row["recordings"] += 1
            row["occurrence_filter_on"] += self.filtered[r.id]
            row["refused_for_a_fish_crow"] += self.fish[r.id] >= REFUSED
            row["any_fish_crow"] += self.fish[r.id] >= FAINT
        for row in tally.values():
            row["share_refused"] = round(row["refused_for_a_fish_crow"] / row["recordings"], 4)
            row["share_any"] = round(row["any_fish_crow"] / row["recordings"], 4)
        return dict(sorted(tally.items()))


if __name__ == "__main__":
    found = Witnesses().table()
    (AUDIT / "audit_witnesses.json").write_text(json.dumps(found, indent=1) + "\n")
    print(json.dumps(found, indent=1))
