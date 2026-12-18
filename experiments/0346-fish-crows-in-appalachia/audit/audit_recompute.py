"""Part A of the audit: claims 1 to 3 recomputed from the cached tables with independent code."""

import json

import numpy as np
from audit_core import AUDIT, AuditContrast, AuditHeard, AuditLists, AuditSample


class Recompute:
    def __init__(self):
        self.sample = s = AuditSample()
        self.contrast = AuditContrast(s)
        self.lists = AuditLists(s)
        self.heard = AuditHeard()
        self.kind = self.lists.kind_of_recordings()
        self.on_disk, self.complete, self.names = self.lists.outings()

    def people(self, mask):
        return len(set(self.sample.person[mask]))

    def hexagons(self, mask):
        return len(set(self.sample.cell_key[mask]))

    def placement(self):
        s = self.sample
        return {
            "recordings": len(s.ids),
            "hexagons_agreeing_with_the_cached_table": s.cells_agree,
            "sample_hexagons_not_on_the_chart": len(s.off_chart),
            "of_those_in_patch_or_around": sum(s.pieces.of(c) in (2, 3, 5) for c in s.off_chart),
            "recordings_in_off_chart_hexagons_patch_or_around": int(
                sum((c not in s.pieces.on_chart) and p in (2, 3, 5) for c, p in zip(s.cells, s.piece))
            ),
            "patch": {"people": self.people(s.patch), "hexagons": self.hexagons(s.patch)},
            "around": {"people": self.people(s.around), "hexagons": self.hexagons(s.around)},
        }

    def checklists(self):
        found = self.lists.lists.values()
        s = self.sample
        clear, country = self.kind == "clear", self.kind == "country"
        return {
            "on_disk": len(self.lists.lists),
            "complete": sum(f["complete"] for f in found),
            "naming_fish_crow": sum(f["fish"] for f in found),
            "carrying_american_or_fish_crow_slash": sum(f["slash"] for f in found),
            "carrying_crow_sp": sum(f["spuh"] for f in found),
            "placed_on_the_map": len(self.lists.cell),
            "not_placed": self.lists.unplaced,
            "lists_whose_recordings_fall_in_two_hexagons": self.lists.straddling,
            "patch": {
                "clear_hexagons": self.hexagons(s.patch & clear),
                "people_in_clear": self.people(s.patch & clear),
                "country_hexagons": self.hexagons(s.patch & country),
                "people_in_country": self.people(s.patch & country),
                "recordings_with_complete_list_naming_none": int((s.patch & self.complete & ~self.names).sum()),
                "recordings_with_list_naming_fish_crow": int((s.patch & self.on_disk & self.names).sum()),
            },
            "around": {
                "clear_hexagons": self.hexagons(s.around & clear),
                "people_in_clear": self.people(s.around & clear),
                "country_hexagons": self.hexagons(s.around & country),
                "people_in_country": self.people(s.around & country),
                "recordings_with_complete_list_naming_none": int((s.around & self.complete & ~self.names).sum()),
                "recordings_with_list_naming_fish_crow": int((s.around & self.on_disk & self.names).sum()),
            },
        }

    def claims(self):
        s, c = self.sample, self.contrast
        pitch = s.pitch
        clear, country = self.kind == "clear", self.kind == "country"
        quiet = self.complete & ~self.names
        named = self.on_disk & self.names
        none_heard = self.heard.none_heard(s.ids)
        return {
            "published": c.patch_gap(pitch),
            "claim_1_clear_hexagons_only": c.patch_gap(pitch, clear),
            "fish_crow_country_only": c.patch_gap(pitch, country),
            "inside_patch_country_minus_clear": {
                a: c.gap(pitch, s.patch & country, s.patch & clear, archive=a) for a in ("A", "B", "both")
            },
            "claim_2_outings_naming_no_fish_crow": c.gap(pitch, s.patch, s.around, quiet, "A"),
            "inside_patch_named_minus_not": c.gap(pitch, s.patch & named, s.patch & quiet, archive="A"),
            "claim_3_no_fish_crow_heard": c.patch_gap(pitch, none_heard),
            "recordings_dropped_for_claim_3": {
                "patch": int((s.patch & ~none_heard).sum()),
                "around": int((s.around & ~none_heard).sum()),
                "lowest_stored_confidence": self.heard.floor,
            },
        }

    def other_estimators(self):
        """The same three claims with a person's recordings averaged directly, and on pitch as measured."""
        s, c = self.sample, self.contrast
        clear = self.kind == "clear"
        quiet = self.complete & ~self.names
        none_heard = self.heard.none_heard(s.ids)
        out = {}
        for name, values in (("conditions_removed_recordings_averaged_per_person", s.pitch), ("pitch_as_measured", s.raw_pitch)):
            plain = name.startswith("conditions")
            out[name] = {
                "published": {a: c.gap(values, s.patch, s.around, None, a, by_recording=plain) for a in ("A", "B", "both")},
                "claim_1": {a: c.gap(values, s.patch, s.around, clear, a, by_recording=plain) for a in ("A", "B", "both")},
                "claim_2": c.gap(values, s.patch, s.around, quiet, "A", by_recording=plain),
                "claim_3": {a: c.gap(values, s.patch, s.around, none_heard, a, by_recording=plain) for a in ("A", "B", "both")},
            }
        return out

    def seeds(self):
        """How far the interval of the thinnest claim moves with the seed."""
        s = self.sample
        clear = self.kind == "clear"
        lows = []
        for seed in range(10):
            found = AuditContrast(s, seed=seed).gap(s.pitch, s.patch, s.around, clear, "B")
            lows.append(found["low"])
        return {"claim_1_archive_B_lower_bound_over_10_seeds": lows}


if __name__ == "__main__":
    work = Recompute()
    found = {
        "placement": work.placement(),
        "checklists": work.checklists(),
        "claims": work.claims(),
        "other_estimators": work.other_estimators(),
        "seeds": work.seeds(),
    }
    (AUDIT / "audit_recompute.json").write_text(json.dumps(found, indent=1) + "\n")
    print(json.dumps(found, indent=1))
