"""Part D of the audit: the verdict rule written again from PLAN.md, and the planted answers dealt again.

Fewer maps and fewer resamples than the experiment (100 maps a truth, 1,000 draws) to stay inside a few minutes.
One truth is added: only Fish Crow country is high, but the pieces around the patch are left exactly as they are,
so that whatever real geography sits among their clear hexagons is still there for the rule to trip on.
"""

import json
from collections import Counter
from multiprocessing import Pool

import numpy as np
from audit_core import AUDIT, AuditContrast, AuditHeard, AuditLists, AuditSample

MAPS = 100
DRAWS = 1000
WORKERS = 12
PUBLISHED = 0.67
NOT, MOSTLY, OPEN = "not Fish Crows", "Fish Crows, at least mostly", "not settled"


class PlanRule:
    """PLAN.md's verdict, from its three sentences."""

    def __init__(self, clear, inside, outing, ear):
        self.clear, self.inside, self.outing, self.ear = clear, inside, outing, ear

    @staticmethod
    def above_zero(found):
        return found["gap"] is not None and found["gap"] > 0 and found["low"] > 0

    def parts(self):
        clear = self.clear
        signs = [clear[a]["gap"] for a in ("A", "B")]
        return {
            "test_1_keeps": self.above_zero(clear["both"]) and all(g is not None and g > 0 for g in signs),
            "test_2_keeps": self.above_zero(self.outing),
            "test_3_keeps": all(self.above_zero(self.ear[a]) for a in ("A", "B")),
            "test_1_loses": clear["both"]["gap"] is not None
            and clear["both"]["gap"] < PUBLISHED / 2
            and clear["both"]["low"] <= 0 <= clear["both"]["high"],
            "country_higher_inside": self.above_zero(self.inside),
        }

    def reading(self):
        p = self.parts()
        if p["test_1_keeps"] and p["test_2_keeps"] and p["test_3_keeps"]:
            return NOT
        if p["test_1_loses"] and p["country_higher_inside"]:
            return MOSTLY
        return OPEN


class World:
    """Held once per worker: the sample, the masks of the three tests, and the pieces to deal."""

    sample = None

    @classmethod
    def load(cls):
        cls.sample = s = AuditSample()
        lists = AuditLists(s)
        kind = lists.kind_of_recordings()
        cls.clear, cls.country = kind == "clear", kind == "country"
        on_disk, complete, names = lists.outings()
        cls.quiet = complete & ~names
        cls.none_heard = AuditHeard().none_heard(s.ids)
        cls.contrast = AuditContrast(s, draws=DRAWS)
        cls.inside = (s.patch | s.around) & np.isfinite(s.pitch)
        cls.units = cls._units(cls.inside)
        cls.patch_units = cls._units(s.patch & np.isfinite(s.pitch))
        people = lambda mask: len(set(s.person[mask & cls.inside]))  # noqa: E731
        cls.country_shift = PUBLISHED * people(s.patch) / people(s.patch & cls.country)

    @classmethod
    def _units(cls, mask):
        s = cls.sample
        rows = np.flatnonzero(mask)
        keys = np.array([f"{s.person[i]}|{s.archive[i]}" for i in rows])
        names, code = np.unique(keys, return_inverse=True)
        mean = np.bincount(code, s.pitch[rows]) / np.bincount(code)
        return {"rows": rows, "code": code, "mean": mean, "archive": np.array([n[-1] for n in names]), "left": s.pitch[rows] - mean[code]}

    @classmethod
    def dealt(cls, units, rng):
        mean = units["mean"].copy()
        for archive in ("A", "B"):
            mine = np.flatnonzero(units["archive"] == archive)
            mean[mine] = units["mean"][rng.permutation(mine)]
        values = cls.sample.pitch.copy()
        values[units["rows"]] = mean[units["code"]] + units["left"]
        return values

    @classmethod
    def verdict(cls, values):
        s, c = cls.sample, cls.contrast
        rule = PlanRule(
            clear=c.patch_gap(values, cls.clear),
            inside=c.gap(values, s.patch & cls.country, s.patch & cls.clear),
            outing=c.gap(values, s.patch, s.around, cls.quiet, "A"),
            ear={a: c.gap(values, s.patch, s.around, cls.none_heard, a) for a in ("A", "B")},
        )
        return rule.reading(), rule.parts(), rule.clear["both"]["gap"], rule.outing["gap"]

    @classmethod
    def whole_patch(cls, seed):
        values = cls.dealt(cls.units, np.random.default_rng([1, seed]))
        values[cls.sample.patch] += PUBLISHED
        return cls.verdict(values)

    @classmethod
    def country_only(cls, seed):
        values = cls.dealt(cls.units, np.random.default_rng([2, seed]))
        values[cls.sample.patch & cls.country] += cls.country_shift
        return cls.verdict(values)

    @classmethod
    def nothing(cls, seed):
        return cls.verdict(cls.dealt(cls.units, np.random.default_rng([3, seed])))

    @classmethod
    def nothing_without_own_scatter(cls, seed):
        """The same deal with each recording set to its person's dealt average, so nothing of the real map is left."""
        flat = dict(cls.units, left=np.zeros_like(cls.units["left"]))
        return cls.verdict(cls.dealt(flat, np.random.default_rng([3, seed])))

    @classmethod
    def country_only_real_surroundings(cls, seed):
        """People dealt inside the patch only, its real gap taken off, then put back on Fish Crow country alone."""
        values = cls.dealt(cls.patch_units, np.random.default_rng([4, seed]))
        values[cls.sample.patch] -= PUBLISHED
        values[cls.sample.patch & cls.country] += cls.country_shift
        return cls.verdict(values)


class Control:
    TRUTHS = ("whole_patch", "country_only", "nothing", "nothing_without_own_scatter", "country_only_real_surroundings")

    def run(self):
        out = {}
        with Pool(WORKERS, initializer=World.load) as pool:
            for truth in self.TRUTHS:
                found = pool.map(getattr(World, truth), range(MAPS))
                parts = Counter(name for _, p, _, _ in found for name, held in p.items() if held)
                out[truth] = {
                    "maps": MAPS,
                    "readings": dict(Counter(reading for reading, _, _, _ in found)),
                    "how_often_each_part_held": dict(parts),
                    "clear_hexagon_contrast_mean": round(float(np.mean([g for _, _, g, _ in found])), 3),
                    "outing_contrast_mean": round(float(np.mean([g for _, _, _, g in found])), 3),
                }
        return out


class RealData:
    @staticmethod
    def verdict():
        World.load()
        reading, parts, _, _ = World.verdict(World.sample.pitch)
        return {"reading": reading, "parts": parts, "country_shift": round(World.country_shift, 3)}


if __name__ == "__main__":
    found = {"rule_on_the_real_sample": RealData.verdict(), "planted": Control().run()}
    (AUDIT / "audit_planted.json").write_text(json.dumps(found, indent=1) + "\n")
    print(json.dumps(found, indent=1))
