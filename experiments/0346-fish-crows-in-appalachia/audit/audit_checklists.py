"""Part C of the audit: what else on the checklists could be a Fish Crow, how clear the clear hexagons are,
and whether the outing test compares like with like."""

import json
from collections import Counter

import numpy as np
from audit_core import AUDIT, AuditContrast, AuditHeard, AuditLists, AuditSample

FLORIDA = {(12, -8), (13, -8)}
UPPER_TEXAS_COAST = {(3, -6)}
PITTSBURGH = {(6, 2)}
OZARKS_AND_WICHITA = {(2, 0), (-1, 0)}


class ChecklistAttack:
    def __init__(self):
        self.sample = s = AuditSample()
        self.lists = AuditLists(s)
        self.contrast = AuditContrast(s)
        self.heard = AuditHeard()
        self.kind = self.lists.kind_of_recordings()
        self.cells = np.empty(len(s.cells), dtype=object)
        self.cells[:] = s.cells

    def _in(self, cells):
        return np.array([c in cells for c in self.sample.cells])

    def other_entries(self):
        found = list(self.lists.lists.values())
        placed = [self.lists.lists[c] for c in self.lists.cell]
        return {
            "american_or_fish_crow_slash": {"lists": sum(f["slash"] for f in found), "without_a_fish_crow": sum(f["slash"] and not f["fish"] for f in found)},
            "crow_sp": {
                "lists": sum(f["spuh"] for f in found),
                "without_a_fish_crow": sum(f["spuh"] and not f["fish"] for f in found),
                "by_state": dict(Counter(f["state"] for f in found if f["spuh"]).most_common()),
            },
            "lists_naming_fish_crow_or_either_entry": sum(f["fish"] or f["slash"] or f["spuh"] for f in found),
            "lists_not_placed_on_the_map": {"lists": len(found) - len(placed), "naming_fish_crow": sum(f["fish"] for c, f in self.lists.lists.items() if c not in self.lists.cell)},
        }

    def clear_hexagons(self):
        """Each clear hexagon: where it is, how many lists and observers stand behind it, and how easily it could be wrong."""
        s = self.sample
        tally = self.lists.tally(doubtful=("slash", "spuh"))
        kinds = self.lists.kinds()
        best = np.array([self.heard.best_fish.get(int(i), 0.0) for i in s.ids])
        out = {}
        for side, mask in (("patch", s.patch), ("around", s.around)):
            rows = []
            for cell in sorted({c for c, m in zip(s.cells, mask) if m and kinds.get(c) == "clear"}):
                here = self._in({cell}) & mask
                lat, lng = s.centre_latlng(cell)
                found = tally[cell]
                rows.append(
                    {
                        "hexagon": list(cell),
                        "centre": [round(lat, 1), round(lng, 1)],
                        "states": dict(Counter(x for x in s.state[here] if x).most_common(3)),
                        "complete_lists": found["complete"],
                        "observers": len(found["observers"]),
                        "places": len(found["locs"]),
                        "lists_with_crow_sp_or_slash": found["doubt"],
                        "people": len(set(s.person[here])),
                        "recordings": int(here.sum()),
                        "recordings_with_a_faint_fish_crow": int((here & (best > 0)).sum()),
                        "chance_of_no_fish_crow_if_one_list_in_ten_names_one": round(0.9 ** found["complete"], 3),
                    }
                )
            out[side] = rows
        return out

    def country_rates(self):
        """In Fish Crow country hexagons with ten or more complete lists: the share of complete lists naming one."""
        tally = self.lists.tally()
        s = self.sample
        out = {}
        for side, mask in (("patch", s.patch), ("around", s.around)):
            cells = {c for c, m in zip(s.cells, mask) if m}
            shares = [f["complete_naming"] / f["complete"] for c, f in tally.items() if c in cells and f["naming"] and f["complete"] >= 10]
            out[side] = {
                "hexagons": len(shares),
                "share_of_lists_naming_fish_crow_quartiles": [round(float(v), 3) for v in np.percentile(shares, [25, 50, 75])],
                "hexagons_with_under_one_list_in_ten": int(sum(v < 0.1 for v in shares)),
            }
        return out

    def claim_1_variants(self):
        s, c = self.sample, self.contrast
        clear = self.kind == "clear"
        strict = self.lists.kind_of_recordings(doubtful=("slash", "spuh")) == "clear"
        north = clear & (s.lat >= 41.0)
        variants = {
            "as_planned": clear,
            "crow_sp_and_slash_count_as_fish_crow": strict,
            "without_the_two_florida_hexagons": clear & ~self._in(FLORIDA),
            "also_without_the_upper_texas_coast": clear & ~self._in(FLORIDA | UPPER_TEXAS_COAST),
            "also_without_the_ozarks_and_wichita": clear & ~self._in(FLORIDA | UPPER_TEXAS_COAST | OZARKS_AND_WICHITA),
            "also_without_the_pittsburgh_hexagon": clear & ~self._in(FLORIDA | UPPER_TEXAS_COAST | OZARKS_AND_WICHITA | PITTSBURGH),
            "around_only_north_of_41": clear & (s.patch | north),
            "no_faint_fish_crow_either": clear & self.heard.none_heard(s.ids) & ~self._in(FLORIDA),
        }
        out = {}
        for name, keep in variants.items():
            out[name] = c.patch_gap(s.pitch, keep) | {
                "clear_hexagons": [len(set(s.cell_key[side & keep])) for side in (s.patch, s.around)]
            }
        return out

    def florida(self):
        """How the two Florida hexagons that count as clear read against the rest of the clear hexagons around the patch."""
        s, c = self.sample, self.contrast
        clear = self.kind == "clear"
        florida = self._in(FLORIDA)
        return {
            "people": len(set(s.person[s.around & clear & florida])),
            "florida_clear_minus_other_clear_around": c.gap(s.pitch, s.around & clear & florida, s.around & clear & ~florida),
        }

    def surroundings(self):
        """How the clear hexagons around the patch sit against the rest of what is around it."""
        s, c = self.sample, self.contrast
        clear = self.kind == "clear"
        florida, north = self._in(FLORIDA), s.lat >= 41.0
        return {
            "patch_clear_minus_everything_around": c.patch_gap(s.pitch, clear | s.around),
            "around_clear_minus_around_rest": c.gap(s.pitch, s.around & clear, s.around & ~clear),
            "around_clear_without_florida_minus_around_rest": c.gap(s.pitch, s.around & clear & ~florida, s.around & ~clear),
            "around_clear_north_of_41_minus_south_without_florida": c.gap(
                s.pitch, s.around & clear & north, s.around & clear & ~north & ~florida
            ),
            "patch_minus_piece_2": c.gap(s.pitch, s.patch, s.piece == 2),
            "patch_minus_piece_5_florida": c.gap(s.pitch, s.patch, s.piece == 5),
        }

    def claim_2_variants(self):
        s, c = self.sample, self.contrast
        on_disk, complete, names = self.lists.outings()
        _, _, doubtful = self.lists.outings(doubtful=("slash", "spuh"))
        quiet = complete & ~names
        archive_a = s.archive == "A"
        country = self.kind == "country"
        return {
            "as_planned_complete_list_naming_none": c.gap(s.pitch, s.patch, s.around, quiet, "A"),
            "every_archive_A_recording": c.gap(s.pitch, s.patch, s.around, archive_a, "A"),
            "any_complete_list_whatever_it_names": c.gap(s.pitch, s.patch, s.around, complete, "A"),
            "no_list_on_disk": c.gap(s.pitch, s.patch, s.around, archive_a & ~on_disk, "A"),
            "list_names_none_and_no_crow_sp_or_slash": c.gap(s.pitch, s.patch, s.around, complete & ~doubtful, "A"),
            "list_names_none_inside_fish_crow_country_both_sides": c.gap(s.pitch, s.patch, s.around, quiet & country, "A"),
            "list_names_a_fish_crow_both_sides": c.gap(s.pitch, s.patch, s.around, on_disk & names, "A"),
            "people_with_a_complete_list_all_their_archive_A_recordings": c.gap(
                s.pitch, s.patch, s.around, archive_a & np.isin(s.person, np.unique(s.person[quiet])), "A"
            ),
            "counts": {
                "patch_quiet_recordings_by_kind_of_hexagon": dict(Counter(self.kind[s.patch & quiet]).most_common()),
                "around_quiet_recordings_by_kind_of_hexagon": dict(Counter(self.kind[s.around & quiet]).most_common()),
                "around_quiet_recordings_in_the_upper_texas_coast_hexagon": int((s.around & quiet & self._in(UPPER_TEXAS_COAST)).sum()),
            },
        }

    def faint_inside_the_patch(self):
        """Recordings with a faint Fish Crow heard against the rest, inside the patch and around it."""
        s, c = self.sample, self.contrast
        faint = ~self.heard.none_heard(s.ids)
        return {
            "patch_faint_minus_none": c.gap(s.pitch, s.patch & faint, s.patch & ~faint),
            "around_faint_minus_none": c.gap(s.pitch, s.around & faint, s.around & ~faint),
        }


if __name__ == "__main__":
    attack = ChecklistAttack()
    found = {
        "other_entries": attack.other_entries(),
        "clear_hexagons": attack.clear_hexagons(),
        "fish_crow_country_list_rates": attack.country_rates(),
        "claim_1_variants": attack.claim_1_variants(),
        "florida": attack.florida(),
        "surroundings": attack.surroundings(),
        "claim_2_variants": attack.claim_2_variants(),
        "faint_fish_crow_recordings": attack.faint_inside_the_patch(),
    }
    (AUDIT / "audit_checklists.json").write_text(json.dumps(found, indent=1) + "\n")
    print(json.dumps(found, indent=1))
