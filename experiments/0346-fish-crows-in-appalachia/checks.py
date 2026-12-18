"""The plan's tests 1 to 3 on any set of pitch values, and the verdict they give."""

import numpy as np
from patchgap import ARCHIVES, PUBLISHED, PersonPlaces  # isort: skip

SLOPE_DRAWS = 4000
FISH_CROW = "Fish Crow"


class Checks:
    def __init__(self, sample, lists, heard):
        self.sample = s = sample
        kind = lists.kind(s.cell)
        self.clear, self.country = kind == "clear", kind == "country"
        self.share = lists.share(s.cell)
        self.on_disk, complete, names = lists.for_recordings(s.ids)
        self.quiet_outing, self.named_outing = complete & ~names, self.on_disk & names
        self.no_fish_heard = np.array(
            [not any(species == FISH_CROW for _, _, species, _ in heard.rows.get(int(i), [])) for i in s.ids]
        )

    def sizes(self):
        s = self.sample
        people = lambda mask: len(np.unique(s.person[mask]))  # noqa: E731
        hexagons = lambda mask: len(np.unique(s.cell[mask], axis=0))  # noqa: E731
        out = {}
        for name, side in (("patch", s.patch), ("around", s.around)):
            out[name] = {
                "people": people(side),
                "hexagons": hexagons(side),
                "people_in_clear_hexagons": people(side & self.clear),
                "clear_hexagons": hexagons(side & self.clear),
                "people_in_fish_crow_country": people(side & self.country),
                "fish_crow_country_hexagons": hexagons(side & self.country),
                "archive_A_recordings": int((side & (s.archive == "A")).sum()),
                "with_a_list_on_disk": int((side & self.on_disk).sum()),
                "with_a_complete_list_naming_no_fish_crow": int((side & self.quiet_outing).sum()),
                "people_with_such_a_list": people(side & self.quiet_outing),
                "with_a_list_naming_fish_crow": int((side & self.named_outing).sum()),
                "people_with_a_list_naming_fish_crow": people(side & self.named_outing),
                "recordings_with_a_fish_crow_heard_under_0.25": int((side & ~self.no_fish_heard).sum()),
            }
        return out

    def by_place(self, values):
        s = self.sample
        inside = {a: s.gap(values, s.patch & self.country, s.patch & self.clear, archive=a) for a in ARCHIVES + ("both",)}
        return {
            "clear_hexagons_only": s.patch_gap(values, self.clear),
            "fish_crow_country_only": s.patch_gap(values, self.country),
            "inside_the_patch_country_minus_clear": inside,
        }

    def slope(self, values):
        """Semitones per unit share of lists naming Fish Crow, across the patch's people."""
        s = self.sample
        keep = s.patch & np.isfinite(values) & np.isfinite(self.share)
        voices = PersonPlaces(s.person, s.cell, values, keep)
        people, who = np.unique(voices.person, return_inverse=True)
        count = np.bincount(who)
        x = np.bincount(who, self.share[voices.rows]) / count
        y = np.bincount(who, voices.values) / count
        pick = np.random.default_rng(346).integers(0, len(people), (SLOPE_DRAWS, len(people)))
        draws = [np.polyfit(x[p], y[p], 1)[0] for p in pick]
        low, high = np.percentile(draws, [2.5, 97.5])
        return {
            "people": len(people),
            "share_of_lists_naming_fish_crow_10th_to_90th": [round(float(v), 3) for v in np.percentile(x, [10, 90])],
            "semitones_per_unit_share": [round(float(v), 2) for v in (np.polyfit(x, y, 1)[0], low, high)],
        }

    def by_outing(self, values):
        s = self.sample
        return {
            "lists_naming_no_fish_crow": s.patch_gap(values, self.quiet_outing, ("A",))["A"],
            "inside_the_patch_named_minus_not": s.gap(
                values, s.patch & self.named_outing, s.patch & self.quiet_outing, archive="A"
            ),
        }

    def by_ear(self, values):
        return self.sample.patch_gap(values, self.no_fish_heard)

    def all(self, values):
        return {"by_place": self.by_place(values), "by_outing": self.by_outing(values), "by_ear": self.by_ear(values)}


class Verdict:
    """The plan's rule, fixed before any of these numbers existed."""

    NOT, MOSTLY, OPEN = "not Fish Crows", "Fish Crows, at least mostly", "not settled"

    def __init__(self, found):
        self.clear = found["by_place"]["clear_hexagons_only"]
        self.inside = found["by_place"]["inside_the_patch_country_minus_clear"]["both"]
        self.outing = found["by_outing"]["lists_naming_no_fish_crow"]
        self.ear = found["by_ear"]

    @staticmethod
    def _above(gap):
        return gap["gap"] is not None and gap["low"] > 0

    def parts(self):
        clear = self.clear
        known = all(clear[a]["gap"] is not None for a in ARCHIVES + ("both",))
        return {
            "clear_hexagons_keep_the_gap": bool(
                known and self._above(clear["both"]) and all(clear[a]["gap"] > 0 for a in ARCHIVES)
            ),
            "outings_without_fish_crow_keep_the_gap": bool(self._above(self.outing)),
            "stricter_listening_keeps_the_gap": bool(all(self._above(self.ear[a]) for a in ARCHIVES)),
            "clear_hexagons_lose_the_gap": bool(
                known and clear["both"]["gap"] < PUBLISHED / 2 and clear["both"]["low"] <= 0 <= clear["both"]["high"]
            ),
            "fish_crow_country_is_higher_inside_the_patch": bool(self._above(self.inside)),
        }

    def reading(self):
        p = self.parts()
        if (
            p["clear_hexagons_keep_the_gap"]
            and p["outings_without_fish_crow_keep_the_gap"]
            and p["stricter_listening_keeps_the_gap"]
        ):
            return self.NOT
        if p["clear_hexagons_lose_the_gap"] and p["fish_crow_country_is_higher_inside_the_patch"]:
            return self.MOSTLY
        return self.OPEN
