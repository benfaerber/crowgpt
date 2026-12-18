"""Claim 1: is the West-East pitch gap really there again in Xeno-canto people found in no other archive?

Recomputed from the cached measurements with the audit's own loader, then
attacked: copies, the same person under another spelling, company in the field,
one person or place carrying it, other ways of averaging, other pitch
readings, and whether the interval can be trusted with twelve western people.
"""

import json
import pickle
import re
import sqlite3
import unicodedata
from collections import defaultdict
from pathlib import Path

import numpy as np
import secondpitch
from crowtable import (
    DATA, EAST, MEASURED, OUTSIDE, PITCH, SCRATCH, WEST, Conditions, MainTable, People, Rows,
    cached, flat, hand_drawn_region, km,
)
from scipy import stats

HERE = Path(__file__).resolve().parent
EXPERIMENT_DROPPED = (108, 111, 331, 341, 387)
SAME_SOUND = (108, 331, 341, 342, 387)


def hz(semitones):
    return round(float(440 * 2 ** (semitones / 12)), 1)


class Outsiders:
    """Measured Xeno-canto recordings by people the experiment's merging finds in no other archive."""

    def __init__(self, source, people):
        parts, done = cached("parts"), cached("measured")
        archives = defaultdict(set)
        for r in source.rows:
            archives[people.of[r["id"]]].add(r["archive"])
        self.rows = [
            r
            for r in source.rows
            if r["archive"] == OUTSIDE
            and archives[people.of[r["id"]]] == {OUTSIDE}
            and not done.get(r["id"], {"refused": True})["refused"]
        ]
        self.items = [done[r["id"]] for r in self.rows]
        self.traces = {r["id"]: parts[r["id"]]["trace"] for r in self.rows}
        self.ids = np.array([r["id"] for r in self.rows])
        self.person = np.array([people.of[r["id"]] for r in self.rows])
        self.shown = np.array([r["shown"] for r in self.rows])
        self.lat = np.array([r["lat"] for r in self.rows])
        self.lng = np.array([r["lng"] for r in self.rows])
        self.month = np.array([r["day"].month for r in self.rows])
        self.grade = np.array([r["quality"] for r in self.rows])
        self.calls = np.array([len(i["measures"]) for i in self.items])
        self.region = np.array([hand_drawn_region(a, b) for a, b in zip(self.lat, self.lng)])
        with np.errstate(all="ignore"):
            self.pitch = np.array([np.nanmedian(i["measures"], 0)[PITCH] for i in self.items])
        self.west = np.isin(self.region, WEST)
        self.east = np.isin(self.region, EAST)

    def with_another_corvid(self, least=0.1):
        """Files in which BirdNET, at any moment, also named a raven or a Fish Crow."""
        db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
        marks = ",".join("?" * len(self.ids))
        found = {
            rid
            for (rid,) in db.execute(
                f"""select distinct recording_id from detections where recording_id in ({marks})
                    and confidence >= ? and species != 'American Crow'
                    and (species like '%Raven%' or species like '%Crow%')""",
                [*self.ids.tolist(), least],
            )
        }
        db.close()
        return np.isin(self.ids, list(found))

    def other_readings(self):
        lowest = pickle.loads((MEASURED / "audit-pitch.pkl").read_bytes())
        period = secondpitch.stored()
        with np.errstate(all="ignore"):
            partial = np.array(
                [12 * np.log2(np.nanmedian(lowest[i][:, 0]) / 440) if i in lowest else np.nan for i in self.ids]
            )
            waveform = np.array([np.nanmedian(period[i]) if i in period else np.nan for i in self.ids])
        return {"lowest partial (0326's audit)": partial, "waveform period (this audit)": waveform}


class Lookalikes:
    """Main-archive names that could be an outsider under another spelling."""

    def __init__(self, source):
        self.source = source
        db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
        main = [name for name, letter in source.letters.items() if letter != OUTSIDE]
        marks = ",".join("?" * len(main))
        self.names = {who for (who,) in db.execute(f"select distinct recordist from recordings where source in ({marks})", main) if who}
        db.close()
        for detail in source.details.values():
            user = detail.get("user") or {}
            self.names |= {user[k] for k in ("name", "login") if user.get(k)}
        self.places = defaultdict(list)
        for r in source.rows:
            if r["archive"] != OUTSIDE:
                for name in r["names"]:
                    self.places[name].append((r["lat"], r["lng"]))

    @staticmethod
    def words(name):
        plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().casefold()
        return [w for w in re.split(r"[^a-z]+", plain) if w]

    def alike(self, mine, theirs):
        a, b = flat(mine), flat(theirs)
        short, long = sorted((a, b), key=len)
        if len(short) >= 7 and short in long:
            return True
        x, y = self.words(mine), self.words(theirs)
        if len(x) < 2 or len(y) < 2 or x[-1] != y[-1] or len(x[-1]) < 4:
            return False
        first, other = sorted((x[0], y[0]), key=len)
        return len(first) >= 3 and other.startswith(first)

    def of(self, shown, lat, lng):
        found = []
        for name in sorted(self.names):
            if self.alike(shown, name):
                spots = self.places.get(flat(name), [])
                nearest = min((float(km(a, b, lat, lng).min()) for a, b in spots), default=None)
                found.append({"crow_files_in_main_archives": len(spots), "nearest_km": None if nearest is None else round(nearest)})
        return found


class Company:
    """Main-archive accounts that recorded beside an outsider."""

    def __init__(self, source):
        self.main = [r for r in source.rows if r["archive"] != OUTSIDE]
        self.lat = np.array([r["lat"] for r in self.main])
        self.lng = np.array([r["lng"] for r in self.main])
        self.day = np.array([r["day"].toordinal() for r in self.main])

    def beside(self, rows, within_km, within_days):
        accounts = set()
        for r in rows:
            near = (km(r["lat"], r["lng"], self.lat, self.lng) < within_km) & (
                np.abs(self.day - r["day"].toordinal()) <= within_days
            )
            accounts |= {self.main[j]["account"] for j in np.flatnonzero(near)}
        return len(accounts)


class Gap:
    """West minus East over person averages, with several ways of putting an interval on it."""

    def __init__(self, west, east, seed=17):
        self.west, self.east = np.asarray(west, float), np.asarray(east, float)
        self.rng = np.random.default_rng(seed)

    @classmethod
    def of(cls, person, value, west, east, centre=np.mean):
        def side(which):
            which = which & np.isfinite(value)
            return [centre(value[which & (person == p)]) for p in np.unique(person[which])]

        return cls(side(west), side(east))

    @property
    def value(self):
        return float(self.west.mean() - self.east.mean())

    def _draws(self, count):
        w = self.west[self.rng.integers(0, len(self.west), (count, len(self.west)))].mean(1)
        e = self.east[self.rng.integers(0, len(self.east), (count, len(self.east)))].mean(1)
        return w - e

    def percentile(self, count=20000):
        return [round(float(v), 2) for v in np.percentile(self._draws(count), [2.5, 97.5])]

    def welch(self):
        a, b = self.west, self.east
        error = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
        freedom = error**4 / (
            (a.var(ddof=1) / len(a)) ** 2 / (len(a) - 1) + (b.var(ddof=1) / len(b)) ** 2 / (len(b) - 1)
        )
        reach = stats.t.ppf(0.975, freedom) * error
        return {
            "interval": [round(self.value - reach, 2), round(self.value + reach, 2)],
            "standard_error": round(float(error), 2),
            "p_two_sided": float(f"{2 * stats.t.sf(abs(self.value) / error, freedom):.2g}"),
        }

    def studentised(self, count=20000):
        """Bootstrap of the t statistic, which holds its level better than percentiles in small groups."""
        a, b = self.west, self.east
        error = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
        wa = a[self.rng.integers(0, len(a), (count, len(a)))]
        eb = b[self.rng.integers(0, len(b), (count, len(b)))]
        errors = np.sqrt(wa.var(1, ddof=1) / len(a) + eb.var(1, ddof=1) / len(b))
        t = (wa.mean(1) - eb.mean(1) - self.value) / np.maximum(errors, 1e-9)
        low, high = np.percentile(t, [2.5, 97.5])
        return [round(float(self.value - high * error), 2), round(float(self.value - low * error), 2)]

    def dealt(self, count=2_000_000, batch=100_000):
        """How often people dealt at random between the sides give a gap as low, and as large either way."""
        both, n = np.concatenate([self.west, self.east]), len(self.west)
        total = both.sum()
        low = far = 0
        for _ in range(count // batch):
            keys = self.rng.random((batch, len(both)))
            chosen = np.argpartition(keys, n - 1, axis=1)[:, :n]
            west = both[chosen].sum(1)
            gaps = west / n - (total - west) / (len(both) - n)
            low += int((gaps <= self.value + 1e-12).sum())
            far += int((np.abs(gaps) >= abs(self.value) - 1e-12).sum())
        return {"one_sided": float(f"{(1 + low) / (1 + count):.2g}"), "two_sided": float(f"{(1 + far) / (1 + count):.2g}"), "deals": count}

    def rank_test(self):
        return float(f"{stats.mannwhitneyu(self.west, self.east, alternative='two-sided').pvalue:.2g}")

    def without_each(self):
        west = [float(np.delete(self.west, i).mean() - self.east.mean()) for i in range(len(self.west))]
        east = [float(self.west.mean() - np.delete(self.east, i).mean()) for i in range(len(self.east))]
        return {
            "leaving_out_one_western_person": [round(max(west), 2), round(min(west), 2)],
            "leaving_out_one_eastern_person": [round(max(east), 2), round(min(east), 2)],
        }

    def summary(self):
        return {
            "people_west": len(self.west),
            "people_east": len(self.east),
            "west_hz": hz(self.west.mean()),
            "east_hz": hz(self.east.mean()),
            "gap_semitones": round(self.value, 2),
            "percentile_interval": self.percentile(),
        }

    def brief(self):
        if len(self.west) < 3 or len(self.east) < 3:
            return {"people_west": len(self.west), "people_east": len(self.east), "gap_semitones": round(self.value, 2) if len(self.west) and len(self.east) else None}
        return self.summary() | {"welch_interval": self.welch()["interval"]}


class Coverage:
    """Does a percentile interval from 12 and 34 people hold the true gap 95% of the time?

    Small groups are drawn from the main archives' own people, where the gap
    of all of them plays the part of the truth.
    """

    def __init__(self, west, east, seed=5):
        self.west, self.east = west, east
        self.truth = west.mean() - east.mean()
        self.rng = np.random.default_rng(seed)

    def run(self, sizes=(12, 34), trials=4000, draws=1000):
        held = {"percentile": 0, "welch": 0, "studentised": 0}
        for _ in range(trials):
            gap = Gap(self.rng.choice(self.west, sizes[0], replace=False), self.rng.choice(self.east, sizes[1], replace=False))
            gap.rng = self.rng
            for name, (low, high) in (
                ("percentile", np.percentile(gap._draws(draws), [2.5, 97.5])),
                ("welch", gap.welch()["interval"]),
                ("studentised", gap.studentised(draws)),
            ):
                held[name] += low <= self.truth <= high
        return {name: round(count / trials, 3) for name, count in held.items()} | {"trials": trials}


class OutsideAudit:
    def __init__(self):
        self.source = Rows()
        self.people = People(self.source.rows)
        self.out = Outsiders(self.source, self.people)
        self.main = MainTable(source=self.source)
        self.results = {}

    def gap(self, keep=None, value=None, west=None, east=None, centre=np.mean):
        o = self.out
        keep = np.ones(len(o.ids), bool) if keep is None else keep
        value = o.pitch if value is None else value
        west = o.west if west is None else west
        east = o.east if east is None else east
        return Gap.of(o.person[keep], value[keep], west[keep], east[keep], centre)

    def as_published(self):
        o = self.out
        keep = ~np.isin(o.ids, EXPERIMENT_DROPPED)
        gap = self.gap(keep)
        return {
            "files_measured": len(o.ids),
            "people_before_copies": len(np.unique(o.person)),
            "people_before_copies_west": len(np.unique(o.person[o.west])),
            "people_before_copies_east": len(np.unique(o.person[o.east])),
            "files_after_the_experiments_five": int(keep.sum()),
            "people": len(np.unique(o.person[keep])),
        } | gap.summary() | {
            "studentised_interval": gap.studentised(),
            "welch": gap.welch(),
            "dealt": gap.dealt(),
            "rank_test_p": gap.rank_test(),
            "person_spread_semitones": {"west": round(float(gap.west.std(ddof=1)), 2), "east": round(float(gap.east.std(ddof=1)), 2)},
        } | gap.without_each()

    def main_archives(self):
        m = self.main
        gap = Gap.of(m.person, m.raw[:, PITCH], np.isin(m.region, WEST), np.isin(m.region, EAST))
        self.main_gap = gap
        period = secondpitch.stored()
        with np.errstate(all="ignore"):
            waveform = np.array([np.nanmedian(period[i]) if i in period else np.nan for i in m.ids])
        both = np.isfinite(waveform) & np.isfinite(m.raw[:, PITCH])
        return gap.summary() | {
            "person_spread_semitones": {"west": round(float(gap.west.std(ddof=1)), 2), "east": round(float(gap.east.std(ddof=1)), 2)},
            "standard_error_expected_for_12_and_34": round(
                float(np.sqrt(gap.west.var(ddof=1) / 12 + gap.east.var(ddof=1) / 34)), 2
            ),
            "by_the_audits_waveform_reading": Gap.of(m.person, waveform, np.isin(m.region, WEST), np.isin(m.region, EAST)).summary(),
            "waveform_reading_within_1.5_semitones_of_the_experiments": round(
                float((np.abs(waveform[both] - m.raw[both, PITCH] - np.median(waveform[both] - m.raw[both, PITCH])) < 1.5).mean()), 2
            ),
        }

    def identity(self):
        o = self.out
        names, company = Lookalikes(self.source), Company(self.source)
        table, alike = [], set()
        by_id = {r["id"]: r for r in o.rows}
        for person in np.unique(o.person):
            mine = o.person == person
            rows = [by_id[i] for i in o.ids[mine]]
            found = names.of(o.shown[mine][0], o.lat[mine], o.lng[mine])
            if found:
                alike.add(person)
            table.append(
                {
                    "side": "+".join(sorted({"West" if w else "East" if e else "Pacific Northwest" for w, e in zip(o.west[mine], o.east[mine])})),
                    "files": int(mine.sum()),
                    "lookalike_names_in_main_archives": found,
                    "main_accounts_within_1km_same_day": company.beside(rows, 1, 0),
                    "main_accounts_within_5km_and_2_days": company.beside(rows, 5, 2),
                }
            )
        self.alike = alike
        self.accompanied = {
            person
            for person, row in zip(np.unique(o.person), table)
            if row["main_accounts_within_5km_and_2_days"]
        }
        west = [t for t in table if "West" in t["side"]]
        east = [t for t in table if "East" in t["side"]]
        return {
            "people_with_a_lookalike": len(alike),
            "western_people_with_a_lookalike": sum(bool(t["lookalike_names_in_main_archives"]) for t in west),
            "eastern_people_with_a_lookalike": sum(bool(t["lookalike_names_in_main_archives"]) for t in east),
            "western_people_with_company_within_5km_2_days": sum(bool(t["main_accounts_within_5km_and_2_days"]) for t in west),
            "eastern_people_with_company_within_5km_2_days": sum(bool(t["main_accounts_within_5km_and_2_days"]) for t in east),
            "western_people_with_company_within_1km_same_day": sum(bool(t["main_accounts_within_1km_same_day"]) for t in west),
            "eastern_people_with_company_within_1km_same_day": sum(bool(t["main_accounts_within_1km_same_day"]) for t in east),
            "people_with_a_lookalike_detail": [t for t in table if t["lookalike_names_in_main_archives"]],
        }

    def western_people(self):
        o = self.out
        keep = ~np.isin(o.ids, SAME_SOUND)
        out = []
        for person in np.unique(o.person[keep & o.west]):
            mine = keep & o.west & (o.person == person) & np.isfinite(o.pitch)
            elsewhere = keep & o.east & (o.person == person) & np.isfinite(o.pitch)
            out.append(
                {
                    "regions": sorted(set(o.region[mine])),
                    "places": sorted({f"{a:.1f}N {-b:.1f}W" for a, b in zip(o.lat[mine], o.lng[mine])}),
                    "files": int(mine.sum()),
                    "calls": int(o.calls[mine].sum()),
                    "pitch_hz": hz(o.pitch[mine].mean()),
                    "own_eastern_files_hz": hz(o.pitch[elsewhere].mean()) if elsewhere.any() else None,
                }
            )
        return sorted(out, key=lambda r: r["pitch_hz"])

    def attacks(self):
        o = self.out
        clean = ~np.isin(o.ids, SAME_SOUND)
        base = self.gap(clean)
        people = o.person
        both_sides = {p for p in np.unique(people) if (o.west & (people == p)).any() and (o.east & (people == p)).any()}
        state = np.array([self._state(a, b) for a, b in zip(o.lat, o.lng)])
        found = {
            "copies found by the audit dropped instead (five files, one of them missed by the experiment)": base.summary()
            | {"welch": base.welch(), "dealt": base.dealt(), "studentised_interval": base.studentised()},
            "also without the ten people who look like someone in the main archives": self.gap(clean & ~np.isin(people, list(self.alike))).brief(),
            "also without anyone with a main-archive account within 5 km and 2 days": self.gap(clean & ~np.isin(people, list(self.accompanied))).brief(),
            "without both of those": self.gap(clean & ~np.isin(people, list(self.alike | self.accompanied))).brief(),
            "people who recorded on both sides left out": self.gap(clean & ~np.isin(people, list(both_sides))).brief(),
            "medians of each person's files": self.gap(clean, centre=np.median).brief(),
            "files, not people (no interval: files of one person are not independent)": self._by_file(clean),
            "people with five or more calls measured": self._enough_calls(clean, 5),
            "West as California only": self.gap(clean, west=o.region == "California").brief(),
            "West as interior West only": self.gap(clean, west=o.region == "Interior West").brief(),
            "without the two edge places (Saskatchewan at 103W, east slope of the Cascades at 120.7W)": self.gap(
                clean & ~((o.lng > -104) & o.west) & ~((o.lng < -120) & (o.region == "Interior West"))
            ).brief(),
            "Pacific Northwest counted as West": self.gap(clean, west=o.west | (o.region == "Pacific Northwest")).brief(),
            "April to August only": self.gap(clean & np.isin(o.month, (4, 5, 6, 7, 8))).brief(),
            "September to March only": self.gap(clean & ~np.isin(o.month, (4, 5, 6, 7, 8))).brief(),
            "files graded A only": self.gap(clean & (o.grade == "A")).brief(),
            "files graded B or lower": self.gap(clean & (o.grade != "A")).brief(),
            "no file in which BirdNET also named a raven or a Fish Crow": self.gap(clean & ~o.with_another_corvid()).brief(),
        }
        for name, reading in o.other_readings().items():
            found[f"pitch read another way: {name}"] = self.gap(clean, value=reading).brief()
        found["conditions removed with a model fitted on the main archives only"] = self.gap(clean, value=self._conditions_removed()).brief()
        found["leaving out one western state or province at a time"] = {
            name: round(self.gap(clean & ~(o.west & (state == name))).value, 2) for name in sorted(set(state[o.west & clean]))
        }
        found["the three people with files on both sides, west minus their own east (semitones)"] = [
            round(float(o.pitch[clean & o.west & (people == p)].mean() - o.pitch[clean & o.east & (people == p)].mean()), 2)
            for p in sorted(both_sides)
        ]
        return found

    @staticmethod
    def _state(lat, lng):
        boxes = (
            ("British Columbia", 48.3, 60, -139, -114.05), ("Saskatchewan", 49, 60, -110, -101.4),
            ("Washington", 45.5, 49, -124.8, -116.9), ("Montana", 44.4, 49, -116.05, -104.04),
            ("Nevada", 35, 42, -120, -114.04), ("California", 32.5, 42, -124.5, -114.1),
            ("Colorado", 37, 41, -109.05, -102.04), ("New Mexico", 31.3, 37, -109.05, -103),
            ("Arizona", 31.3, 37, -114.8, -109.04),
        )
        for name, south, north, west, east in boxes:
            if south <= lat < north and west <= lng < east and not (name == "California" and lng > -120 and lat > 39):
                return name
        return "elsewhere"

    def _by_file(self, keep):
        o = self.out
        have = keep & np.isfinite(o.pitch)
        return {
            "files_west": int((have & o.west).sum()),
            "files_east": int((have & o.east).sum()),
            "gap_semitones": round(float(o.pitch[have & o.west].mean() - o.pitch[have & o.east].mean()), 2),
            "largest_share_of_western_files_from_one_person": round(
                max(np.unique(o.person[have & o.west], return_counts=True)[1]) / int((have & o.west).sum()), 2
            ),
        }

    def _enough_calls(self, keep, fewest):
        o = self.out
        calls = defaultdict(int)
        for p, side, n in zip(o.person[keep], np.where(o.west[keep], "w", np.where(o.east[keep], "e", "")), o.calls[keep]):
            calls[p, side] += n
        enough = np.array([calls[p, "w" if w else "e" if e else ""] >= fewest for p, w, e in zip(o.person, o.west, o.east)])
        return self.gap(keep & enough).brief()

    def _conditions_removed(self):
        """Pitch left after what noise, level, season, hour and file type predict, learned from the main archives."""
        m, o = self.main, self.out
        design = Conditions._design(m.rows + o.rows, m.items + o.items, {**{r["id"]: m.parts[r["id"]]["trace"] for r in m.rows}, **o.traces})
        x, y = design[: len(m.rows)], m.raw[:, PITCH]
        have = np.isfinite(y)
        centre, scale = x[have].mean(0), x[have].std(0) + 1e-9
        a = (x[have] - centre) / scale
        weights = np.linalg.solve(a.T @ a + 300.0 * np.eye(a.shape[1]), a.T @ (y[have] - y[have].mean()))
        return o.pitch - ((design[len(m.rows) :] - centre) / scale) @ weights

    def run(self):
        self.results["as_published"] = self.as_published()
        self.results["main_archives_same_code"] = self.main_archives()
        self.results["identity"] = self.identity()
        self.results["western_people"] = self.western_people()
        self.results["attacks"] = self.attacks()
        self.results["interval_coverage_at_12_and_34"] = Coverage(self.main_gap.west, self.main_gap.east).run()
        return self.results


def main():
    SCRATCH.mkdir(parents=True, exist_ok=True)
    results = OutsideAudit().run()
    (HERE / "outside-audit.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
