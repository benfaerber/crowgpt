"""Part B: is the rough coast there in views of the call that echo and the comb's own pitch dependence touch differently?"""

import json

import numpy as np
from audit0345_data import ARCHIVES, HERE, AuditRows, by_archive, show
from audit0345_remeasure import VIEWS, Remeasured
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold

PAIRS = ("coast against East", "coast against West", "West against East")
ECHO = ("fall_after_60ms", "fall_after_120ms", "rise_before_60ms")
LOUD_DB = 30


class EchoStudy:
    def __init__(self):
        self.rows = rows = AuditRows()
        self.again = Remeasured(rows)
        self.pairs = {k: v for k, v in rows.planned_pairs().items() if k in PAIRS}

    def _places(self, values, keep=None):
        return {name: by_archive(self.rows, values, here, there, keep) for name, (here, there) in self.pairs.items()}

    def every_view(self):
        return {name: self._places(self.again.view(name)) for name in VIEWS}

    def loud_only(self):
        """The echo views where the call stands far enough above the floor for its tail to be seen."""
        keep = self.rows.snr >= LOUD_DB
        return {
            "recordings": int(keep.sum()),
            **{name: self._places(self.again.view(name), keep) for name in ECHO + ("contrast", "width_10db", "width_3db")},
        }

    def within_thirds_of_tail(self):
        """The contrasts among recordings whose calls die away at the same rate."""
        r, tail = self.rows, self.again.view("fall_after_60ms")
        third = np.full(len(r), -1)
        for archive in ARCHIVES:
            mine = (r.archive == archive) & np.isfinite(tail)
            low, high = np.percentile(tail[mine], [100 / 3, 200 / 3])
            third[mine] = (tail[mine] > low).astype(int) + (tail[mine] > high).astype(int)
        names = ("slowest third to die away", "middle third", "fastest third to die away")
        return {name: self._places(r.harmonic_raw, third == n) for n, name in enumerate(names)}

    def echo_removed(self):
        """What is left of the measure once a model blind to place has used level, floor and the echo views."""
        r, y = self.rows, self.rows.harmonic_raw
        x = np.column_stack([r.snr, r.noise] + [self.again.view(name) for name in ECHO]).astype(float)
        out = np.full(len(y), np.nan)
        for archive in ARCHIVES:
            mine = np.flatnonzero(r.archive == archive)
            for train, test in GroupKFold(5).split(x[mine], y[mine], r.person[mine]):
                model = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.05, max_depth=4, random_state=0)
                model.fit(x[mine[train]], y[mine[train]])
                out[mine[test]] = y[mine[test]] - model.predict(x[mine[test]])
        return {
            "share_of_variance_explained": round(float(1 - np.var(out) / np.var(y)), 3),
            "places": self._places(out),
        }

    def echo_and_roughness(self):
        """Across recordings of the East alone: does a slower tail go with a rougher call?"""
        r, out = self.rows, {}
        for name in ECHO + ("width_10db",):
            view = self.again.view(name)
            have = r.east & np.isfinite(view)
            out[name] = round(float(np.corrcoef(view[have], r.harmonic_raw[have])[0, 1]), 3)
        return out


def main():
    study = EchoStudy()
    found = {
        "every_view_as_measured": study.every_view(),
        "loud_recordings_only": study.loud_only(),
        "within_thirds_of_tail": study.within_thirds_of_tail(),
        "level_floor_and_echo_removed": study.echo_removed(),
        "correlation_with_contrast_in_the_east": study.echo_and_roughness(),
    }
    (HERE / "audit0345_echo.json").write_text(json.dumps(found, indent=1) + "\n")
    for section in ("every_view_as_measured", "within_thirds_of_tail"):
        print("##", section)
        for view, places in found[section].items():
            for name, gap in places.items():
                show(f"{view} / {name}", gap)
    print("## loud recordings only:", found["loud_recordings_only"]["recordings"])
    for view, places in found["loud_recordings_only"].items():
        if view != "recordings":
            for name, gap in places.items():
                show(f"{view} / {name}", gap)
    print("## level, floor and echo removed:", found["level_floor_and_echo_removed"]["share_of_variance_explained"])
    for name, gap in found["level_floor_and_echo_removed"]["places"].items():
        show(name, gap)
    print("## correlation with contrast in the East", found["correlation_with_contrast_in_the_east"])


if __name__ == "__main__":
    main()
