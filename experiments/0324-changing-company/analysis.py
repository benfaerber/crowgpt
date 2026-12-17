"""Compare cages whose company changed with cages whose company did not."""

import itertools
import json
from datetime import date

import numpy as np
from company import CAGE_OF, CAGES, MEASURES, Table, grouped, read, regroupings, season_matched
from exploratory import explore

SEED = 324
LEAST = 3
SMALLEST_CHANGE = np.log(1.10)


def percent(x):
    return 100 * (np.exp(x) - 1)


class CageTest:
    """Which cage in each comparison changed most, judged against every other assignment."""

    def __init__(self, daily, events):
        self.events = [
            (e, [a.change(daily, LEAST) for a in e.arms]) for e in events
        ]
        self.events = [(e, d) for e, d in self.events if np.isfinite(d[0])]
        self.relative = [self._relative(d) for _, d in self.events]

    @staticmethod
    def _relative(changes):
        """Each cage's change less the mean change of the others in its comparison."""
        d = np.array([c for c in changes if np.isfinite(c)])
        return (d - d.mean()) * len(d) / (len(d) - 1)

    @staticmethod
    def exact(relative):
        observed = np.mean([abs(r[0]) for r in relative])
        null = [np.mean(c) for c in itertools.product(*[np.abs(r) for r in relative])]
        return float(observed), float(np.mean(np.array(null) >= observed - 1e-12)), len(null)

    def result(self):
        size, p, assignments = self.exact(self.relative)
        signed = np.array(
            [e.toward_larger * r[0] for (e, _), r in zip(self.events, self.relative)]
        )
        flips = np.array(list(itertools.product([-1, 1], repeat=len(signed))))
        return {
            "mean_absolute_change": size,
            "p": p,
            "assignments": assignments,
            "leave_one_out": {
                e.name: self._excess(i) for i, (e, _) in enumerate(self.events)
            },
            "toward_larger_company": {
                "by_regrouping": dict(
                    zip((e.name for e, _ in self.events), signed.tolist())
                ),
                "mean": float(signed.mean()),
                "t_interval_regroupings": self._interval(signed),
                "t_interval_cages": self._interval(self._per_cage(signed)),
                "p_sign_flip": float(
                    np.mean(abs((flips * signed).mean(1)) >= abs(signed.mean()) - 1e-12)
                ),
            },
            "comparisons": {
                e.name: {
                    "raw_change": dict(zip((a.cage for a in e.arms), d)),
                    "relative_change": r.tolist(),
                }
                for (e, d), r in zip(self.events, self.relative)
            },
        }

    def _excess(self, left_out):
        kept = [r for i, r in enumerate(self.relative) if i != left_out]
        return float(
            np.mean([abs(r[0]) for r in kept])
            - np.mean([np.mean(np.abs(r[1:])) for r in kept])
        )

    def _per_cage(self, signed):
        cages = grouped(zip((e.moved.cage for e, _ in self.events), signed), lambda x: x[0])
        return np.array([np.mean([v for _, v in g]) for g in cages.values()])

    @staticmethod
    def _interval(x):
        from scipy.stats import t

        if len(x) < 2:
            return None
        half = t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
        return [float(x.mean() - half), float(x.mean() + half)]


class Sensitivity:
    """How large a change the cage test could have seen, from cages that never changed."""

    GRID = np.round(np.log([1.05, 1.1, 1.15, 1.2, 1.3, 1.4, 1.5, 1.75, 2.0, 2.5]), 4)

    def __init__(self, daily, events, draws=2000):
        self.rng = np.random.default_rng(SEED)
        self.draws = draws
        residual, df, self.arms = 0.0, 0, []
        for e in events:
            d = np.array([a.change(daily, LEAST) for a in e.stayed])
            d = d[np.isfinite(d)]
            residual += ((d - d.mean()) ** 2).sum()
            df += len(d) - 1
            self.arms.append(len(d) + 1)
        self.drift = float(np.sqrt(residual / df))
        self.df = df

    def power(self, shift):
        hits = 0
        for _ in range(self.draws):
            relative = []
            for n in self.arms:
                d = self.rng.normal(0, self.drift, n)
                d[0] += shift * self.rng.choice([-1, 1])
                relative.append(CageTest._relative(d))
            hits += CageTest.exact(relative)[1] < 0.05
        return hits / self.draws

    def result(self):
        curve = {f"{percent(s):.0f}%": self.power(s) for s in [0.0, *self.GRID]}
        seen = [s for s in self.GRID if curve[f"{percent(s):.0f}%"] >= 0.8]
        return {
            "drift_sd_log": self.drift,
            "drift_df": self.df,
            "power_by_change": curve,
            "change_seen_four_times_in_five": f"{percent(seen[0]):.0f}%" if seen else None,
        }


class Drift:
    """Early against late dates inside one unchanged company, beside the change across a regrouping."""

    def __init__(self, daily, events, least=2 * LEAST):
        self.within = []
        for (bird, company), days in sorted(
            grouped(daily.items(), lambda kv: kv[0][:2]).items(), key=str
        ):
            days = sorted(days, key=lambda kv: kv[0][2])
            if len(days) < least:
                continue
            half = len(days) // 2
            early, late = days[:half], days[half:]
            self.within.append(
                {
                    "bird": bird,
                    "cage": CAGE_OF[bird],
                    "company": f"{company.label}:{company.size}",
                    "dates": len(days),
                    "apart_days": self._apart(early, late),
                    "change": float(self._mean(late) - self._mean(early)),
                }
            )
        self.across = []
        for e in events:
            for bird, (a, b) in e.moved.birds(daily, LEAST).items():
                self.across.append(
                    {
                        "bird": bird,
                        "cage": e.moved.cage,
                        "regrouping": e.name,
                        "dates": [len(a), len(b)],
                        "before": float(np.mean(a)),
                        "after": float(np.mean(b)),
                        "change": float(np.mean(b) - np.mean(a)),
                    }
                )

    @staticmethod
    def _mean(days):
        return np.mean([v for _, v in days])

    @staticmethod
    def _apart(early, late):
        middle = [np.mean([k[2].toordinal() for k, _ in d]) for d in (early, late)]
        return float(middle[1] - middle[0])

    @staticmethod
    def _by_cage(rows, key):
        groups = grouped(rows, lambda r: (r["cage"], r[key]))
        return np.array([abs(np.mean([r["change"] for r in g])) for g in groups.values()])

    def result(self):
        moved = {r["bird"] for r in self.across}
        within = self._by_cage(self.within, "company")
        across = self._by_cage(self.across, "regrouping")
        return {
            "across": self.across,
            "within": self.within,
            "cage_mean_absolute_across": float(across.mean()),
            "cage_mean_absolute_within": float(within.mean()),
            "within_cages": len(within),
            "bird_mean_absolute_across": float(
                np.mean([abs(r["change"]) for r in self.across])
            ),
            "bird_mean_absolute_within_same_birds": float(
                np.mean([abs(r["change"]) for r in self.within if r["bird"] in moved])
            ),
        }


class Traits:
    """Bird averages against dominance, sociability, sex and age, ranked inside each population."""

    NAMES = ("dominance", "sociability", "sex", "age")
    DRAWS = 100000

    def __init__(self, table):
        self.rng = np.random.default_rng(SEED)
        self.people = {r["name"]: r for r in read("demographics.csv")}
        self.born = {r["individual"]: int(r["Age"]) for r in read("sequences.csv")}
        self.table = table
        self.averages = {m: self._averages(m) for m in MEASURES}

    def _averages(self, measure):
        birds = grouped(self.table.daily(measure).items(), lambda kv: kv[0][0])
        return {
            b: (np.mean([v for _, v in d]), np.mean([k[2].year for k, _ in d]))
            for b, d in birds.items()
            if len(d) >= LEAST
        }

    def _trait(self, name, bird, year):
        r = self.people[bird]
        unseen = float(r["elo_rating"]) == 0 and float(r["csi"]) == 0
        return {
            "dominance": np.nan if unseen else float(r["elo_rating"]),
            "sociability": np.nan if unseen else float(r["csi"]),
            "sex": float(r["sex"] == "m"),
            "age": year - int(r["birth"] or self.born[bird]),
        }[name]

    def rows(self, measure, trait):
        out = [
            (b, v, self._trait(trait, b, year))
            for b, (v, year) in self.averages[measure].items()
        ]
        return [r for r in out if np.isfinite(r[2])]

    def test(self, measure, trait, stratum):
        rows = self.rows(measure, trait)
        strata = [g for g in grouped(rows, stratum).values() if len(g) > 1]
        x = [self._centred([r[1] for r in g]) for g in strata]
        y = [self._centred([r[2] for r in g]) for g in strata]
        scale = np.sqrt(sum(a @ a for a in x) * sum(b @ b for b in y))
        if scale == 0:
            return {"birds": sum(map(len, x)), "rho": None, "p": None}
        rho = sum(a @ b for a, b in zip(x, y)) / scale
        null = np.zeros(self.DRAWS)
        for a, b in zip(x, y):
            null += self.rng.permuted(np.tile(b, (self.DRAWS, 1)), axis=1) @ a
        p = (1 + np.sum(abs(null / scale) >= abs(rho) - 1e-12)) / (1 + self.DRAWS)
        return {"birds": sum(map(len, x)), "rho": float(rho), "p": float(p)}

    @staticmethod
    def _centred(v):
        from scipy.stats import rankdata

        r = rankdata(v) / len(v)
        return r - r.mean()

    def result(self):
        population = lambda r: self.people[r[0]]["population"]
        out = []
        for measure, trait in itertools.product(MEASURES, self.NAMES):
            row = {"measure": measure, "trait": trait}
            row |= self.test(measure, trait, population)
            row["within_cage"] = self.test(measure, trait, lambda r: CAGE_OF[r[0]])
            rows = self.rows(measure, trait)
            row["by_population"] = {
                k: self._single(g)
                for k, g in grouped(rows, population).items()
            }
            out.append(row)
        return holm(out)

    def _single(self, rows):
        x, y = self._centred([r[1] for r in rows]), self._centred([r[2] for r in rows])
        scale = np.sqrt((x @ x) * (y @ y))
        return {"birds": len(rows), "rho": float(x @ y / scale) if scale else None}


def finite(x):
    """Missing changes become null, which strict JSON allows."""
    if isinstance(x, dict):
        return {k: finite(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [finite(v) for v in x]
    return None if isinstance(x, float) and not np.isfinite(x) else x


def holm(rows):
    ranked, floor = sorted(rows, key=lambda r: r["p"]), 0.0
    for i, r in enumerate(ranked):
        floor = max(floor, min(1.0, (len(rows) - i) * r["p"]))
        r["p_holm"] = floor
    return rows


class Analysis:
    def __init__(self, table=None):
        self.raw = table or Table.load()
        self.clean = self.raw.clean()
        self.main = self.clean.undisputed()
        self.events = regroupings()

    def company_test(self, table, measure, events=None):
        return CageTest(table.daily(measure), events or self.events).result()

    def variants(self):
        tables = {
            "dates_corrected_from_file_names": self.clean.redated(),
            "dates_as_typed": self.clean,
            "plain_file_names_only": self.main.routine(),
            "flagged_sequences_kept": self.raw.undisputed(),
            "joined_across_two_second_pauses": self.main.merged(),
        }
        return {k: self.company_test(t, "count") for k, t in tables.items()}

    def season(self):
        return {
            m: {
                e.name: {
                    "raw_change": {a.cage: a.change(self.main.daily(m), LEAST) for a in e.arms},
                    "birds": {
                        a.cage: {b: list(map(len, s)) for b, s in a.birds(self.main.daily(m), LEAST).items()}
                        for a in e.arms
                    },
                }
                for e in season_matched()
            }
            for m in MEASURES
        }

    def dropped(self):
        """Share of each bird's sequences that the marks call incomplete or doubtful."""
        out = {}
        for e in self.events:
            for side, period in (("before", e.moved.before), ("after", e.moved.after)):
                for bird in CAGES[e.moved.cage]:
                    v = [
                        s
                        for s in self.raw.undisputed().sequences
                        if s.bird == bird and (bird, s.company, s.day) in period
                    ]
                    if v:
                        bad = [s for s in v if s.issues]
                        out.setdefault(e.name, {}).setdefault(bird, {})[side] = {
                            "sequences": len(v),
                            "flagged": len(bad),
                            "mean_length_flagged": float(np.mean([s.length for s in bad])) if bad else None,
                            "mean_length_clean": float(np.mean([s.length for s in v if not s.issues])),
                        }
        return out

    def period_means(self):
        """Every bird in every labelled company, as plain averages."""
        out = {}
        for m in MEASURES:
            cells = grouped(self.main.daily(m).items(), lambda kv: kv[0][:2])
            for (bird, company), days in sorted(cells.items(), key=str):
                row = out.setdefault(f"{bird} {company.label}:{company.size}", {})
                row[m] = float(np.exp(np.mean([v for _, v in days])))
                row[f"{m}_dates"] = len(days)
        return out

    @staticmethod
    def passed(test):
        return bool(
            test["p"] < 0.05
            and test["mean_absolute_change"] >= SMALLEST_CHANGE
            and min(test["leave_one_out"].values()) > 0
        )

    def run(self, path):
        tests = {m: self.company_test(self.main, m) for m in MEASURES}
        holm([tests["duration"], tests["spacing"]])
        traits = Traits(self.main)
        result = {
            "coverage": coverage(self),
            "sensitivity": {
                m: Sensitivity(self.main.daily(m), self.events).result() for m in MEASURES
            },
            "primary_passed": self.passed(tests["count"]),
            "company": tests,
            "period_means": self.period_means(),
            "variants": self.variants(),
            "drift": {m: Drift(self.main.daily(m), self.events).result() for m in MEASURES},
            "season_matched": self.season(),
            "dropped": self.dropped(),
            "traits": traits.result(),
        }
        result["exploratory"] = explore(self, result["sensitivity"])
        path.write_text(json.dumps(finite(result), indent=1, allow_nan=False) + "\n")
        for m, t in tests.items():
            print(m, {k: t[k] for k in ("mean_absolute_change", "p", "assignments")})
            print("   ", t["toward_larger_company"])


def coverage(a):
    tables = {
        "all": a.raw,
        "clean": a.clean,
        "clean_and_date_agrees": a.main,
        "plain_file_names_only": a.main.routine(),
    }
    return {
        k: {
            "sequences": len(t.sequences),
            "birds": len({s.bird for s in t.sequences}),
            "dates": len({s.day for s in t.sequences}),
            "files": len({s.file for s in t.sequences}),
        }
        for k, t in tables.items()
    }


def design():
    """Coverage and eligible dates only. No call measurement is printed."""
    a = Analysis()
    print(json.dumps(coverage(a), indent=1))
    views = {
        "main": a.main,
        "corrected": a.clean.redated(),
        "typed": a.clean,
        "plain": a.main.routine(),
    }
    for name, t in views.items():
        for m in ("count", "spacing"):
            daily = t.daily(m)
            print("==", name, m)
            for e in [*a.events, *season_matched()]:
                print("  ", e.name)
                for x in e.arms:
                    n = {b: tuple(map(len, s)) for b, s in x.birds(daily, 1).items()}
                    print("     ", x.cage, n, "eligible", sorted(x.birds(daily, LEAST)))
    traits = Traits(a.main)
    for trait in Traits.NAMES:
        print(trait, len(traits.rows("count", trait)))


def selftest():
    """Replace every measurement with noise, plant a known change and recover it."""
    from dataclasses import dataclass

    @dataclass
    class Noise:
        bird: str
        company: object
        day: date
        values: dict

    table = Analysis().main
    for shift in (0.0, 0.7):
        found = []
        for seed in range(40):
            rng = np.random.default_rng(seed)
            fake = []
            for s in table.sequences:
                moved = s.company.label in ("HL3", "HR4", "KlausGabiResa")
                value = rng.normal(0, 0.5) + shift * moved
                fake.append(Noise(s.bird, s.company, s.day, {"count": value}))
            found.append(CageTest(Table(fake).daily("count"), regroupings()).result())
        print(
            f"planted {shift}: mean |change| {np.mean([f['mean_absolute_change'] for f in found]):.3f},",
            f"p<.05 in {np.mean([f['p'] < 0.05 for f in found]):.2f},",
            f"assignments {found[0]['assignments']}",
        )
