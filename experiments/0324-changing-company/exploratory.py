"""Checks added after the planned result was read. None of them can change the verdict."""

import itertools

import numpy as np
from company import MEASURES, FileDate, History, grouped


class MatchedDrift:
    """The shift across a regrouping beside shifts at every other date, with equal dates each side."""

    def __init__(self, daily, events, each_side=5):
        self.k = each_side
        self.daily = daily
        self.events = events

    def _placebos(self, bird):
        out = []
        cells = grouped(
            [kv for kv in self.daily.items() if kv[0][0] == bird], lambda kv: kv[0][1]
        )
        for days in cells.values():
            v = [x for _, x in sorted(days, key=lambda kv: kv[0][2])]
            for cut in range(self.k, len(v) - self.k + 1):
                out.append(np.mean(v[cut : cut + self.k]) - np.mean(v[cut - self.k : cut]))
        return np.array(out)

    def _side(self, bird, period):
        days = [(k[2], v) for k, v in self.daily.items() if k[0] == bird and k in period]
        return [v for _, v in sorted(days)]

    def result(self):
        rows = []
        for e in self.events:
            for bird in e.moved.birds(self.daily):
                a, b = (self._side(bird, p) for p in (e.moved.before, e.moved.after))
                null = self._placebos(bird)
                if min(len(a), len(b)) < self.k or not len(null):
                    continue
                shift = np.mean(b[: self.k]) - np.mean(a[-self.k :])
                rows.append(
                    {
                        "bird": bird,
                        "regrouping": e.name,
                        "shift": float(shift),
                        "placebo_cuts": len(null),
                        "placebo_mean_absolute": float(abs(null).mean()),
                        "placebo_share_as_large": float(np.mean(abs(null) >= abs(shift))),
                    }
                )
        return {
            "dates_each_side": self.k,
            "birds": rows,
            "mean_absolute_shift": float(np.mean([abs(r["shift"]) for r in rows])),
            "mean_absolute_placebo": float(
                np.mean([r["placebo_mean_absolute"] for r in rows])
            ),
        }


class SignedCheck:
    """Is a shared direction toward larger company unusual among the cages that could have moved?"""

    def __init__(self, test, drift):
        self.test = test
        self.drift = drift

    def result(self):
        from scipy.stats import t

        signs = [e.toward_larger for e, _ in self.test.events]
        relative = self.test.relative
        observed = np.mean([s * r[0] for s, r in zip(signs, relative)])
        null = np.array(
            [
                np.mean([s * x for s, x in zip(signs, c)])
                for c in itertools.product(*relative)
            ]
        )
        spread = self.drift["drift_sd_log"] * np.sqrt(
            sum(1 + 1 / (len(r) - 1) for r in relative)
        ) / len(relative)
        half = t.ppf(0.975, self.drift["drift_df"]) * spread
        return {
            "mean_toward_larger_company": float(observed),
            "p_over_assignments": float(np.mean(abs(null) >= abs(observed) - 1e-12)),
            "interval_from_stable_cage_drift": [
                float(observed - half),
                float(observed + half),
            ],
        }


def date_conflicts(clean):
    conflicts = [s for s in clean.sequences if FileDate(s.file, s.day).disputed]
    stamped = [(s, FileDate(s.file, s.day).day) for s in conflicts]
    moved = [
        s
        for s, day in stamped
        if 2010 <= day.year <= 2015
        and History.company(s.bird, day, s.company) != s.company
    ]
    return {
        "sequences": len(conflicts),
        "files": len({s.file for s in conflicts}),
        "sequences_with_another_company": len(moved),
        "files_with_another_company": len({s.file for s in moved}),
    }


def regroupings_needed(drift_sd, controls=2, target=0.8):
    """Independent moved cages for a two-sided t test to see one consistent change."""
    from scipy.stats import nct, t

    spread = drift_sd * np.sqrt(1 + 1 / controls)
    out = {}
    for change in (1.10, 1.20, 1.30, 1.50):
        n = 2
        while True:
            edge = t.ppf(0.975, n - 1)
            shift = np.log(change) / spread * np.sqrt(n)
            if 1 - nct.cdf(edge, n - 1, shift) >= target:
                break
            n += 1
        out[f"{100 * (change - 1):.0f}%"] = n
    return out


def explore(analysis, sensitivity):
    from analysis import CageTest

    daily = {m: analysis.main.daily(m) for m in MEASURES}
    return {
        "date_conflicts": date_conflicts(analysis.clean),
        "matched_drift": {
            m: MatchedDrift(daily[m], analysis.events).result() for m in MEASURES
        },
        "signed": {
            m: SignedCheck(CageTest(daily[m], analysis.events), sensitivity[m]).result()
            for m in MEASURES
        },
        "regroupings_needed": {
            m: regroupings_needed(sensitivity[m]["drift_sd_log"]) for m in MEASURES
        },
    }
