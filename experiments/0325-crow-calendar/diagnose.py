"""Why the begging score rises in crow-free summer audio. Development half only, run before held-out was opened."""

from __future__ import annotations

import json
import pickle

import numpy as np

from almanac import STAGES
from catalog import HERE, OUT, REPO
from screen import call_meter_control, person_mean
from table import Table
from windows import BANK, module


class BackgroundFiring:
    """Begging score on crow-free windows, as "crow-free" is made stricter and begging recordings are taken out."""

    LEVELS = (0.05, 0.02, 0.01)

    def __init__(self, table: Table):
        self.table = table
        self.rows = {r["id"]: r for r in table.rows if r["half"] == "development"}
        firing = module("exp111", REPO / "experiments" / "0111-how-often-does-the-begging-head-cry-wolf" / "run.py")
        self.score = firing.FrozenBeggingHead().score
        cache = OUT / "quiet_development.pkl"
        if not cache.exists():
            cache.write_bytes(pickle.dumps(self._collect(), protocol=5))
        self.scores = pickle.loads(cache.read_bytes())

    def _collect(self) -> dict:
        out = {}
        for path in sorted(BANK.glob("[0-9]*-*.pkl")):
            for item in pickle.loads(path.read_bytes()):
                if item["id"] in self.rows:
                    corvid = self.table.scores[item["id"]]["corvid"]
                    out[item["id"]] = {level: float(self.score(item["x"][corvid < level].mean(0, keepdims=True))[0])
                                       for level in self.LEVELS if (corvid < level).any()}
        return out

    def report(self) -> dict:
        out = {}
        for level in self.LEVELS:
            rows = [{**self.rows[i], "fires": float(s[level] >= self.table.cut),
                     "calm": (self.table.scores[i]["recording_begging"] or 0) < self.table.cut
                     and self.table.scores[i]["recording_begging"] is not None}
                    for i, s in self.scores.items() if level in s]
            out[f"corvid_below_{level}"] = {
                "every_recording": {s: person_mean([r for r in rows if r["stage"] == s], "fires") for s in STAGES},
                "crow_windows_did_not_fire": {s: person_mean([r for r in rows if r["stage"] == s and r["calm"]], "fires")
                                              for s in STAGES}}
        return out


def main() -> None:
    from run import tidy

    table = Table()
    out = tidy({"background_firing": BackgroundFiring(table).report(), "call_meter": call_meter_control(table, "development")})
    (HERE / "diagnosis.json").write_text(json.dumps(out, indent=2) + "\n")
    for level, block in out["background_firing"].items():
        for name, stages in block.items():
            print(level, name, {s: (v.get("mean"), v["people"]) for s, v in stages.items()})
    print(json.dumps(out["call_meter"], indent=0).replace("\n", " "))


if __name__ == "__main__":
    main()
