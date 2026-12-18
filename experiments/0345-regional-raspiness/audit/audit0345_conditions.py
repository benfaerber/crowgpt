"""Part B: can signal level, noise floor, file format or the removal of conditions fake the rough coast and West?"""

import json

import numpy as np
from audit0345_data import ARCHIVES, HERE, AuditRows, PersonGap, by_archive, show
from audit0345_files import file_facts
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold

PAIRS = ("coast against East", "coast against West", "West against East")


class Slices:
    """The coast and West contrasts inside one slice of the recordings at a time."""

    def __init__(self, rows):
        self.rows = rows
        self.pairs = {k: v for k, v in rows.planned_pairs().items() if k in PAIRS}
        self.kinds = {"conditions removed": rows.harmonic, "as measured": rows.harmonic_raw}

    def within(self, keep):
        return {
            kind: {name: by_archive(self.rows, values, here, there, keep) for name, (here, there) in self.pairs.items()}
            for kind, values in self.kinds.items()
        }

    def thirds(self, values):
        """Thirds of a condition, cut inside each archive."""
        r, out = self.rows, np.zeros(len(self.rows), int)
        for archive in ARCHIVES:
            mine = r.archive == archive
            low, high = np.percentile(values[mine], [100 / 3, 200 / 3])
            out[mine] = (values[mine] > low).astype(int) + (values[mine] > high).astype(int)
        return out

    def by_thirds(self, values):
        third = self.thirds(values)
        return {name: self.within(third == n) for n, name in enumerate(("lowest third", "middle third", "highest third"))}

    def by_value(self, labels, fewest=40):
        return {
            str(value): self.within(labels == value)
            for value in np.unique(labels)
            if (labels == value).sum() >= fewest
        }


class ConditionsByPlace:
    """Whether the coast's or the West's recordings were made in different conditions."""

    def __init__(self, rows, extra):
        self.rows, self.extra = rows, extra

    def report(self):
        r = self.rows
        columns = {
            "signal above noise (dB)": r.snr,
            "noise floor (dB)": r.noise,
            "calls measured": r.calls.astype(float),
            "year": r.year.astype(float),
            "share m4a": (r.format == "m4a").astype(float),
            "share wav": (r.format == "wav").astype(float),
            "share stereo": (self.extra["channels"] == 2).astype(float),
            "bit rate (kbps)": self.extra["kbps"],
        }
        pairs = {k: v for k, v in r.planned_pairs().items() if k in PAIRS}
        return {
            column: {name: by_archive(r, values, here, there) for name, (here, there) in pairs.items()}
            for column, values in columns.items()
        }


class FileKinds:
    """What the source files are, archive by archive and side by side."""

    def __init__(self, rows, facts):
        self.rows = rows
        self.kind = np.array(
            [
                "{codec}, {kbps:.0f} kbps, {rate} Hz, {channels} channel(s)".format(**facts[int(i)])
                if facts[int(i)]["codec"] == "mp3" and rows.archive[n] == "A"
                else facts[int(i)]["codec"]
                for n, i in enumerate(rows.ids)
            ]
        )

    def report(self):
        r, out = self.rows, {}
        for archive in ARCHIVES:
            mine = r.archive == archive
            names, counts = np.unique(self.kind[mine], return_counts=True)
            out[f"archive {archive}, source files"] = {str(k): int(v) for k, v in zip(names, counts)}
        for side, mask in (("coast", r.coast), ("West", r.west), ("East", r.east)):
            mine = mask & (r.archive == "B")
            out[f"archive B, {side}, share by format"] = {
                f: round(float((r.format[mine] == f).mean()), 3) for f in ("m4a", "wav", "mp3")
            }
        return out


class OwnRemoval:
    """Conditions removed the audit's way: a boosted model, fitted on other people, blind to place."""

    def __init__(self, rows, extra):
        self.rows = rows
        bed = np.where(np.isnan(rows.bed), np.nanmean(rows.bed, 0), rows.bed)
        day = np.array([np.datetime64(d).astype("datetime64[D]").astype(int) for d in rows.date])
        season = 2 * np.pi * ((day % 365.25) / 365.25)
        self.x = np.column_stack(
            [
                bed - bed.mean(1, keepdims=True),
                bed.mean(1),
                rows.noise,
                rows.snr,
                np.sin(season),
                np.cos(season),
                rows.year,
                rows.calls,
                rows.format == "m4a",
                rows.format == "wav",
                extra["kbps"],
                extra["rate"],
                extra["channels"],
            ]
        ).astype(float)

    def residual(self, fit_on=None):
        """What is left of the measure; `fit_on` limits the recordings the model learns from."""
        r, y = self.rows, self.rows.harmonic_raw
        out = np.full(len(y), np.nan)
        fit_on = np.ones(len(y), bool) if fit_on is None else fit_on
        for archive in ARCHIVES:
            mine = np.flatnonzero(r.archive == archive)
            for train, test in GroupKFold(5).split(self.x[mine], y[mine], r.person[mine]):
                train = mine[train][fit_on[mine[train]]]
                model = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.05, max_depth=4, random_state=0)
                model.fit(self.x[train], y[train])
                out[mine[test]] = y[mine[test]] - model.predict(self.x[mine[test]])
        return out

    def share_explained(self, left):
        y = self.rows.harmonic_raw
        return round(float(1 - np.var(left) / np.var(y)), 3)


class Matched:
    """Each coast recording against other-side recordings of the same archive and format at the same level and floor."""

    SNR_DB, NOISE_DB = 1.5, 3.0

    def __init__(self, rows):
        self.rows = rows

    def gap(self, here, there, draws=2000):
        r, y = self.rows, self.rows.harmonic_raw
        gaps, who = [], []
        pool = np.flatnonzero(there)
        for i in np.flatnonzero(here):
            near = pool[
                (r.archive[pool] == r.archive[i])
                & (r.format[pool] == r.format[i])
                & (np.abs(r.snr[pool] - r.snr[i]) <= self.SNR_DB)
                & (np.abs(r.noise[pool] - r.noise[i]) <= self.NOISE_DB)
            ]
            if len(near) >= 3:
                gaps.append(y[i] - y[near].mean())
                who.append(i)
        gaps, who = np.array(gaps), np.array(who)
        out = {}
        for archive in ARCHIVES + ("both",):
            use = np.ones(len(who), bool) if archive == "both" else r.archive[who] == archive
            out[archive] = PersonGap(
                r.person[who][use], gaps[use], np.ones(use.sum(), bool), np.zeros(use.sum(), bool), draws
            ).first_side()
        return out | {"recordings_matched": int(len(who)), "recordings_wanted": int(here.sum())}


def main():
    rows, facts = AuditRows(), file_facts()
    extra = {
        key: np.array([facts[int(i)][key] for i in rows.ids], float) for key in ("kbps", "rate", "channels")
    }
    slices, own = Slices(rows), OwnRemoval(rows, extra)
    pairs = {k: v for k, v in rows.planned_pairs().items() if k in PAIRS}
    blind = own.residual()
    east_only = own.residual(fit_on=rows.east)
    found = {
        "file_kinds": FileKinds(rows, facts).report(),
        "conditions_by_place": ConditionsByPlace(rows, extra).report(),
        "within_format": slices.by_value(rows.format),
        "within_thirds_of_signal_above_noise": slices.by_thirds(rows.snr),
        "within_thirds_of_noise_floor": slices.by_thirds(rows.noise),
        "within_stereo_or_mono": slices.by_value(extra["channels"].astype(int)),
        "within_years": {
            name: slices.within(keep)
            for name, keep in (
                ("before 2015", rows.year < 2015),
                ("2015 to 2020", (rows.year >= 2015) & (rows.year <= 2020)),
                ("2021 on", rows.year >= 2021),
            )
        },
        "own_removal_blind_to_place": {
            "share_of_variance_explained": own.share_explained(blind),
            "places": {name: by_archive(rows, blind, here, there) for name, (here, there) in pairs.items()},
        },
        "own_removal_learned_in_the_East_only": {
            "places": {name: by_archive(rows, east_only, here, there) for name, (here, there) in pairs.items()},
        },
        "matched_on_archive_format_level_and_floor": {
            name: Matched(rows).gap(here, there) for name, (here, there) in pairs.items()
        },
    }
    (HERE / "audit0345_conditions.json").write_text(json.dumps(found, indent=1) + "\n")
    Printer().all(found)


class Printer:
    def all(self, found):
        print("## file kinds", json.dumps(found["file_kinds"], indent=1))
        print("## conditions by place (first minus second)")
        for column, gaps in found["conditions_by_place"].items():
            for name, gap in gaps.items():
                show(f"{column} / {name}", gap)
        for section in (
            "within_format",
            "within_thirds_of_signal_above_noise",
            "within_thirds_of_noise_floor",
            "within_stereo_or_mono",
            "within_years",
        ):
            print("##", section)
            for part, kinds in found[section].items():
                for kind, gaps in kinds.items():
                    for name, gap in gaps.items():
                        show(f"{part} / {kind} / {name}", gap)
        for section in ("own_removal_blind_to_place", "own_removal_learned_in_the_East_only"):
            print("##", section, found[section].get("share_of_variance_explained", ""))
            for name, gap in found[section]["places"].items():
                show(name, gap)
        print("## matched")
        for name, gap in found["matched_on_archive_format_level_and_floor"].items():
            show(f"{name} ({gap['recordings_matched']} of {gap['recordings_wanted']} recordings matched)", gap)


if __name__ == "__main__":
    main()
