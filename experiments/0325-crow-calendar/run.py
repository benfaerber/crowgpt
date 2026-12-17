"""0325: do adult American Crow calls change with the breeding season and the time of day?

    nice -n 10 pipelines/representation/.venv-birdnet/bin/python experiments/0325-crow-calendar/run.py develop
    nice -n 10 pipelines/representation/.venv-birdnet/bin/python experiments/0325-crow-calendar/run.py confirm

Needs catalog.py, windows.py and measure.py to have run. `develop` opens the development half only and writes
locked.json; `confirm` refuses to run without it.
"""

from __future__ import annotations

import json
import sys

import numpy as np

from catalog import HERE
from contrasts import (AnnualCurve, Units, hour, hour_side, realigned, same_place, same_winter, season, season_side)
from screen import PositiveControl, Screen, SeasonInBackground, call_meter_control
import transplant
from table import MEASURES, NUISANCE, Table

BAR = 0.20
EXTRA = ("brightness", "snr")


def tidy(value):
    if isinstance(value, dict):
        return {str(k): tidy(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [tidy(v) for v in value]
    if isinstance(value, (float, np.floating)):
        return None if not np.isfinite(value) else float(f"{float(value):.4g}")
    return int(value) if isinstance(value, np.integer) else value


class Study:
    def __init__(self):
        self.table = Table()
        self.adults, self.everyone = self.table.adult(True), self.table.adult(False)
        self.units = Units(self.adults, MEASURES + EXTRA + ("company", "quiet_tonality", "quiet_centroid", "log_seconds"))

    def counts(self) -> dict:
        out = {}
        for half in ("development", "held_out", "second"):
            rows = [r for r in self.adults if r["half"] == half]
            out[half] = {"catalog": sum(r["half"] == half for r in self.table.rows), "with_adult_calls": len(rows),
                         "people": len({r["who"] for r in rows}), "calls": sum(r["n_calls"] for r in rows),
                         "bouts": sum(r["n_bouts"] for r in rows)}
            for name, side, pair in (("season", season_side, {"winter", "breeding"}), ("dawn", hour_side, {"day", "dawn"}),
                                     ("evening", hour_side, {"day", "evening"})):
                sides = {}
                for r in rows:
                    sides.setdefault(r["who"], set()).add(side(r))
                out[half][f"people_with_both_{name}"] = sum(pair <= s for s in sides.values())
        return out

    def contrasts(self, half: str) -> dict:
        rows, units = self.adults, self.units
        single = {"keep": lambda r: r["company"] < 0.5826}
        return {
            "season": season(rows, half, units).table(),
            "season_unadjusted": season(rows, half, units).table(adjusted=False),
            "season_no_begging_screen": season(self.everyone, half, units).table(),
            "season_one_crow": season(rows, half, units, **single).table(),
            "season_same_place": season(rows, half, units, block=same_place).table(),
            "season_same_winter": season(rows, half, units, block=same_winter).table(),
            "season_no_latitude_shift": season(realigned(rows, 0.0), half, units).table(),
            "season_steeper_latitude_shift": season(realigned(rows, 4.5), half, units).table(),
            "season_recording_itself": season(rows, half, units, measures=EXTRA + NUISANCE[1:], nuisance=()).table(False),
            "dawn": hour(rows, half, units).table(),
            "dawn_unadjusted": hour(rows, half, units).table(adjusted=False),
            "dawn_one_crow": hour(rows, half, units, **single).table(),
            "dawn_recording_itself": hour(rows, half, units, measures=EXTRA + NUISANCE[1:], nuisance=()).table(False),
            "evening": hour(rows, half, units, late=True).table(),
        }

    def transplant(self) -> dict:
        levels = {"all": np.array([r["snr"] for r in self.adults if r["half"] == "development"])}
        for side in (season_side, hour_side):
            for r in self.adults:
                if r["half"] == "development" and side(r):
                    levels.setdefault(side(r), []).append(r["snr"])
        labels = {"season": season_side, "hour": hour_side}
        mixes = transplant.main(self.table, labels, levels)
        slopes = {"season": season(self.adults, "development", self.units),
                  "hour": hour(self.adults, "development", self.units)}
        return transplant.Bias(mixes, self.units, slopes).report()


def locked() -> dict:
    return json.loads((HERE / "locked.json").read_text())


def choose(table: dict, bias: dict) -> str:
    """Largest development effect relative to its own error, once background alone cannot explain a third of it."""
    ranked = sorted(table, key=lambda m: -abs(table[m]["effect"] / table[m]["se"]))
    sound = [m for m in ranked if abs(bias[m]["adjusted"]["bias"]) < abs(table[m]["effect"]) / 3]
    return (sound or ranked)[0]


def develop() -> None:
    study = Study()
    out = {"counts": study.counts(), "units": study.units.scale,
           "screen": Screen(study.table).report(), "positive_control": PositiveControl(study.table).report("development"),
           "development": study.contrasts("development"), "transplant": study.transplant()}
    curve = AnnualCurve(study.adults, study.units, MEASURES)
    scene = study.table.scene()
    lock = {"season_primary": choose(out["development"]["season"], out["transplant"]["season"]["observed"]),
            "hour_secondary": choose(out["development"]["dawn"], out["transplant"]["hour"]["observed"]),
            "units": study.units.scale, "annual_shape": {m: v.tolist() for m, v in curve.shape.items()}}
    lock["season_sign"] = float(np.sign(out["development"]["season"][lock["season_primary"]]["effect"]))
    lock["hour_sign"] = float(np.sign(out["development"]["dawn"][lock["hour_secondary"]]["effect"]))
    out["annual_curve"] = {m: dict(zip(("height", "highest_day", "lowest_day"), curve.height(m))) for m in MEASURES}
    out["rattle"] = PositiveControl(study.table, "rattle", None, scene).report("development")
    (HERE / "locked.json").write_text(json.dumps(tidy(lock), indent=2) + "\n")
    (HERE / "development.json").write_text(json.dumps(tidy(out), indent=2) + "\n")
    print(json.dumps(tidy(lock), indent=1))


def verdict(result: dict, sign: float, bias: float) -> dict:
    low, high = result["ci95"]
    checks = {"same_sign": bool(np.sign(result["effect"]) == sign), "size": bool(abs(result["effect"]) >= BAR),
              "interval_excludes_zero": bool(low > 0 or high < 0), "p_below_05": bool(result["p"] < 0.05),
              "background_bias_below_a_third": bool(abs(bias) < abs(result["effect"]) / 3)}
    return {**checks, "passed": all(checks.values())}


def confirm() -> None:
    lock, early = locked(), json.loads((HERE / "development.json").read_text())
    study = Study()
    assert tidy(study.units.scale) == lock["units"]
    out = dict(early)
    for half in ("held_out", "second"):
        out[half] = study.contrasts(half)
        out[half]["positive_control"] = PositiveControl(study.table).report(half)
        out[half]["positive_control_calm"] = PositiveControl(study.table, background="calm_quiet_begs").report(half)
        out[half]["call_meter"] = call_meter_control(study.table, half)
        out[half]["rattle"] = PositiveControl(study.table, "rattle", None).report(half)
        out[half]["annual_curve"] = AnnualCurve(study.adults, study.units, MEASURES).score(half)
    out["pooled"] = {"season": season(study.adults, "all", study.units).table(),
                     "dawn": hour(study.adults, "all", study.units).table()}
    out["embeddings"] = SeasonInBackground(study.table).report()
    for key, block, pair in (("season_primary", "season", "season"), ("hour_secondary", "dawn", "hour")):
        measure, sign = lock[key], lock[key.split("_")[0] + "_sign"]
        bias = early["transplant"][pair]["observed"][measure]["adjusted"]["bias"]
        second = out["second"][block][measure]
        out[key] = {"measure": measure, "development": early["development"][block][measure],
                    "held_out": out["held_out"][block][measure],
                    "held_out_checks": verdict(out["held_out"][block][measure], sign, bias), "second_archive": second,
                    "second_archive_confirms": bool(np.sign(second["effect"]) == sign and second["p"] < 0.05)}
    (HERE / "results.json").write_text(json.dumps(tidy(out), indent=2) + "\n")
    print(json.dumps(tidy({k: out[k] for k in ("season_primary", "hour_secondary")}), indent=1))


if __name__ == "__main__":
    {"develop": develop, "confirm": confirm}[sys.argv[1]]()
