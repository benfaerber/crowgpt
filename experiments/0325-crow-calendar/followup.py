"""After the results: is "longer when breeding" adults, leaked begging, or calls lost in spring noise? Exploratory."""

from __future__ import annotations

import json
import pickle

import numpy as np

from catalog import HERE, OUT
from contrasts import BREEDING, Contrast, season_side
from run import Study, tidy

SETS = ("development", "held_out", "second", "unselected", "all")
TWO = ("duration", "harshness")
STRICTER = (-3.0, -4.0)


def before_laying(row):
    return "breeding" if row["stage"] == "pre_laying" else ("winter" if row["stage"] == "winter" else None)


def at_the_nest(row):
    nesting = row["stage"] == "eggs_and_nestlings" and row["aligned"] < BREEDING[1]
    return "breeding" if nesting else ("winter" if row["stage"] == "winter" else None)


class FollowUp:
    def __init__(self):
        self.study = Study()
        self.units = self.study.units

    def _sets(self, rows: list[dict], side) -> dict:
        out = {}
        for name in SETS:
            kept = [r for r in rows if r["half"] != "development"] if name == "unselected" else rows
            half = "all" if name == "unselected" else name
            contrast = Contrast(kept, half, side, ("winter", "breeding"), self.units, measures=TWO)
            out[name] = {m: contrast.fit(m).report() for m in TWO}
        return out

    def stricter_screen(self) -> dict:
        table, planned, out = self.study.table, self.study.table.cut, {}
        for cut in STRICTER:
            table.cut = cut
            out[f"begging_below_{cut:g}"] = self._sets(table.adult(True), season_side)
        table.cut = planned
        return out

    def loud_only(self) -> dict:
        return self._sets([r for r in self.study.adults if r["snr"] >= 25], season_side)

    def lost_in_noise(self) -> dict:
        """Winter-background value of the bouts that survive a spring background, minus that of all bouts."""
        mixes = pickle.loads((OUT / "transplant.pkl").read_bytes())
        kept = {(m["side"], m["excerpt"]): m["values"] for m in mixes if m["pair"] == "season" and m["mode"] == "observed"}
        out, rng = {}, np.random.default_rng(0)
        for m in TWO:
            heard = [(v[m], kept[("breeding", e)] is not None) for (s, e), v in kept.items() if s == "winter" and v]
            value, alive = np.array([h[0] for h in heard]) / self.units.scale[m], np.array([h[1] for h in heard])
            draws = rng.integers(0, len(value), (5000, len(value)))
            boot = [value[d][alive[d]].mean() - value[d].mean() for d in draws]
            out[m] = {"shift": float(value[alive].mean() - value.mean()), "ci95": np.percentile(boot, [2.5, 97.5]).tolist(),
                      "bouts": len(value), "survive": int(alive.sum())}
        return out

    def milliseconds(self) -> dict:
        winter = [r["duration"] for r in self.study.adults if season_side(r) == "winter"]
        base = float(2 ** np.median(winter))
        return {"winter_median_ms": base, "one_unit_log2": self.units.scale["duration"],
                "ms_for_0.1_units": base * (2 ** (0.1 * self.units.scale["duration"]) - 1)}

    def report(self) -> dict:
        adults = self.study.adults
        return {"planned_contrast": self._sets(adults, season_side), "before_laying": self._sets(adults, before_laying),
                "at_the_nest": self._sets(adults, at_the_nest), "stricter_screen": self.stricter_screen(),
                "loud_calls_only": self.loud_only(), "lost_in_noise": self.lost_in_noise(), "scale": self.milliseconds()}


if __name__ == "__main__":
    result = tidy(FollowUp().report())
    (HERE / "followup.json").write_text(json.dumps(result, indent=2) + "\n")
    for name, block in {**result, **result.pop("stricter_screen")}.items():
        if "all" not in block:
            print(name, block)
            continue
        for half, pair in block.items():
            print(name, half, *(f"{m} {r['effect']} {r['ci95']} p={r['p']} n={r['people']} |" for m, r in pair.items()))
