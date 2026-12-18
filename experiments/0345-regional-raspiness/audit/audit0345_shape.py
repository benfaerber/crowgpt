"""Part B: how much of the raspiness map is left when pitch and shape are removed by something other than one line."""

import json

import numpy as np
from audit0345_data import ARCHIVES, HERE, AuditRows, show
from audit0345_meter import AfterRemoval
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold

PLANNED = ("pitch", "pitch_rise", "pitch_fall", "duration")
BINS = 10


class Removal:
    """What a model of some measures, fitted on other people of the same archive, leaves of another measure."""

    def __init__(self, rows, target="harmonic_contrast"):
        self.rows, self.y = rows, rows.measure(target)

    def _x(self, names):
        x = np.column_stack([self.rows.measure(k) for k in names])
        return x, np.isfinite(x)

    def _folds(self):
        r = self.rows
        for archive in ARCHIVES:
            mine = np.flatnonzero(r.archive == archive)
            for train, test in GroupKFold(10).split(mine, groups=r.person[mine]):
                yield mine[train], mine[test]

    def line(self, names, fit_on=None):
        x, have = self._x(names)
        x = np.hstack([np.where(have, x, 0.0), ~have[:, (~have).any(0)], np.ones((len(x), 1))])
        return self._cross_fit(x, fit_on, lambda a, b: np.linalg.lstsq(a, b, rcond=None)[0], lambda m, a: a @ m)

    def bent(self, names, fit_on=None):
        x, _ = self._x(names)

        def fit(a, b):
            return HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_depth=5, random_state=0).fit(a, b)

        return self._cross_fit(x, fit_on, fit, lambda m, a: m.predict(a))

    def _cross_fit(self, x, fit_on, fit, predict):
        out = np.full(len(self.y), np.nan)
        fit_on = np.ones(len(self.y), bool) if fit_on is None else fit_on
        for train, test in self._folds():
            train = train[fit_on[train]]
            out[test] = self.y[test] - predict(fit(x[train], self.y[train]), x[test])
        return out

    def inside_places(self, names, bins=BINS):
        """Steps over tenths of each measure, learned only from recordings of the same hexagon and archive.

        Place cannot stand in for shape here: every hexagon keeps its own level while the steps are fitted.
        """
        r = self.rows
        x, have = self._x(names)
        steps = []
        for column, known in zip(x.T, have.T):
            edges = np.percentile(column[known], np.linspace(0, 100, bins + 1)[1:-1])
            which = np.where(known, np.searchsorted(edges, column), bins)
            steps.append(np.eye(bins + 1)[which][:, 1:])
        design = np.hstack(steps) if bins > 1 else np.where(have, x, 0.0)
        place = np.array([f"{a}|{q}:{s}" for a, (q, s) in zip(r.archive, r.cell)])
        out = np.full(len(self.y), np.nan)
        for train, test in self._folds():
            a, b = self._centred(design[train], place[train]), self._centred(self.y[train][:, None], place[train])[:, 0]
            slope = np.linalg.lstsq(a, b, rcond=None)[0]
            shift = design[test] @ slope
            out[test] = self.y[test] - (shift - (design[train] @ slope).mean())
        return out

    @staticmethod
    def _centred(values, place):
        _, where = np.unique(place, return_inverse=True)
        count = np.bincount(where).astype(float)
        mean = np.stack([np.bincount(where, column) / count for column in values.T], 1)
        return values - mean[where]

    def share(self, left):
        have = np.isfinite(left)
        return round(float(1 - np.var(left[have]) / np.var(self.y[have])), 3)


class PlannedLine:
    """The slopes of the experiment's own line, fitted on all of each archive."""

    def __init__(self, rows):
        self.rows = rows

    def slopes(self):
        r, out = self.rows, {}
        for archive in ARCHIVES:
            mine = r.archive == archive
            x = np.column_stack([r.measure(k)[mine] for k in PLANNED])
            have = np.isfinite(x).all(1)
            design = np.column_stack([x[have], np.ones(have.sum())])
            slope = np.linalg.lstsq(design, r.harmonic[mine][have], rcond=None)[0]
            out[archive] = {name: round(float(v), 3) for name, v in zip(PLANNED, slope)}
        return out


class Curves:
    """The measure as it came, by fifths of pitch and of length, side by side."""

    def __init__(self, rows):
        self.rows = rows

    def share_in_the_lowest_third(self, name="pitch"):
        r = self.rows
        by = r.measure(name, raw=True)
        out = {}
        for side, mask in (("East", r.east), ("West", r.west), ("coast", r.coast)):
            low = np.zeros(len(r), bool)
            for archive in ARCHIVES:
                mine = r.archive == archive
                low |= mine & (by <= np.nanpercentile(by[mine], 100 / 3))
            out[side] = round(float(low[mask].mean()), 3)
        return out

    def by_fifths(self, name):
        r = self.rows
        by, y = r.measure(name, raw=True), r.harmonic_raw
        edges = np.nanpercentile(by, [20, 40, 60, 80])
        fifth = np.where(np.isfinite(by), np.searchsorted(edges, by), -1)
        out = {"edges": [round(float(e), 2) for e in edges]}
        for side, mask in (("East", r.east), ("West", r.west), ("coast", r.coast)):
            out[side] = [
                {"recordings": int((mask & (fifth == n)).sum()), "db": round(float(y[mask & (fifth == n)].mean()), 2)}
                for n in range(5)
            ]
        return out


def main():
    rows = AuditRows()
    removal, after = Removal(rows), AfterRemoval(rows)
    kinds = {
        "one line, as the experiment": removal.line(PLANNED),
        "bent model, the same four measures": removal.bent(PLANNED),
        "bent model, pitch alone": removal.bent(("pitch",)),
        "bent model, length alone": removal.bent(("duration",)),
        "bent model, the two pitch changes alone": removal.bent(("pitch_rise", "pitch_fall")),
        "one line learned in the East only": removal.line(PLANNED, fit_on=rows.east),
        "bent model learned in the East only": removal.bent(PLANNED, fit_on=rows.east),
        "one line learned inside hexagons": removal.inside_places(PLANNED, bins=1),
        "steps learned inside hexagons": removal.inside_places(PLANNED),
    }
    found = {
        name: {
            "share_of_variance_explained": removal.share(left),
            "across_archives": after.across(left),
            "places": after.places(left),
        }
        for name, left in kinds.items()
    }
    pitch = Removal(rows, "pitch")
    reverse = {
        "pitch as it is": rows.measure("pitch"),
        "one line on harmonics": pitch.line(("harmonic_contrast",)),
        "bent model on harmonics": pitch.bent(("harmonic_contrast",)),
    }
    found["pitch_with_harmonics_removed"] = {
        name: {"across_archives": after.across(left), "places": after.places(left)} for name, left in reverse.items()
    }
    curves = Curves(rows)
    found["planned_line_db_per_unit"] = PlannedLine(rows).slopes()
    found["share_of_recordings_in_the_lowest_third_of_pitch"] = curves.share_in_the_lowest_third()
    found["contrast_as_measured_by_fifths"] = {name: curves.by_fifths(name) for name in ("pitch", "duration", "pitch_fall")}
    (HERE / "audit0345_shape.json").write_text(json.dumps(found, indent=1) + "\n")
    for name, part in found.items():
        if name in ("contrast_as_measured_by_fifths", "planned_line_db_per_unit", "share_of_recordings_in_the_lowest_third_of_pitch"):
            print("##", name, json.dumps(part))
            continue
        if name == "pitch_with_harmonics_removed":
            for kind, inner in part.items():
                print("## pitch:", kind, {k: v["skill"] for k, v in inner["across_archives"].items()})
                for place, gap in inner["places"].items():
                    show(place, gap)
            continue
        print("##", name, part["share_of_variance_explained"], {k: v["skill"] for k, v in part["across_archives"].items()})
        for place, gap in part["places"].items():
            show(place, gap)


if __name__ == "__main__":
    main()
