"""Score the audit's re-embedded calls and backgrounds.

  nice -n 10 pipelines/representation/.venv-birdnet/bin/python \
      experiments/0327-fresh-witnesses/audit_report.py
"""

import json

import audit_far
import audit_ground
import audit_sound
import numpy as np
from audit import HERE, SEED, Audit, Classifier, Contest, interval
from scipy.stats import norm
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupKFold


def shelf(folder, data):
    """Cached arrays for every recording of a dataset, stacked by name."""
    rows = []
    for r in data.rows:
        with np.load(folder / f"{r['source']}-{r['ref']}.npz") as stored:
            rows.append({k: stored[k] for k in stored.files})
    return rows


class Treated:
    """The flight rule retrained and retested under one treatment of the sound."""

    def __init__(self, audit):
        self.audit, self.fresh, self.corpus = audit, audit.fresh, audit.corpus
        stack = lambda rows, k: np.array([r[k] for r in rows], float)
        sealed, train = (shelf(audit_sound.OUT, d) for d in (self.fresh, self.corpus))
        self.sealed = {k: stack(sealed, k) for k in audit_sound.TREATMENTS}
        self.train = {k: stack(train, k) for k in audit_sound.TREATMENTS}
        self.contest = Contest(self.fresh)
        self.home = Contest(self.corpus)
        self.folds = list(GroupKFold(5).split(self.corpus.who, groups=self.corpus.who))

    def fit(self, x):
        c = self.corpus
        return Classifier().fit(x, c.who, c.slug, c.flying)

    def folded(self, x):
        c, out = self.corpus, np.zeros(len(x))
        for a, b in self.folds:
            out[b] = Classifier().fit(x[a], c.who[a], c.slug[a], c.flying[a])(x[b])
        return out

    def compare(self, train, sealed):
        """Score on the sealed set and in corpus folds, each against the untouched calls."""
        s = self.fit(train)(sealed)
        full = self.folded(self.train["full"])
        return {"sealed": self.contest.report(s),
                "sealed_full_minus_this": self.contest.gap(self.audit.s, s),
                "corpus_folds": self.home.report(self.folded(train)),
                "corpus_full_minus_this": self.home.gap(full, self.folded(train))}

    def fidelity(self):
        a, b = self.sealed["full"], self.fresh.call
        cosine = (a * b).sum(1) / np.linalg.norm(a, axis=1) / np.linalg.norm(b, axis=1)
        return {"median_cosine_cache_to_audio": round(float(np.median(cosine)), 4),
                "lowest": round(float(cosine.min()), 4),
                "score_from_audio": round(self.contest.score(self.audit.rules["call"](a)), 3)}


class Control:
    """A task of similar difficulty that distance does not create. Does it need the treble?"""

    def __init__(self, treated):
        self.t = treated

    def run(self):
        c = self.t.corpus
        told, y = c.party != "U", c.party == "M"
        who, slug, found = c.who[told], c.slug[told], {}
        for kind in ("full", "narrow"):
            x, s = self.t.train[kind][told], np.zeros(told.sum())
            for a, b in GroupKFold(5).split(x, groups=who):
                s[b] = Classifier().fit(x[a], who[a], slug[a], y[told][a])(x[b])
            found[kind] = round(self.auc(s, y[told], who), 3)
        return found | {"recordings": [int(y.sum()), int((told & ~y).sum())]}

    @staticmethod
    def auc(s, y, who):
        out = np.zeros(len(y))
        for c in (False, True):
            _, code, counts = np.unique(who[y == c], return_inverse=True, return_counts=True)
            out[y == c] = 1 / counts[code]
        w = out[y][:, None] * out[~y][None]
        return float((w * (np.sign(s[y][:, None] - s[~y][None]) / 2 + 0.5)).sum() / w.sum())


class Distance:
    """How much of the rule is distance, and what is left when that direction is taken out?"""

    LEVEL = 6

    def __init__(self, treated):
        self.t = treated
        self.mean = treated.train["full"].mean(0)
        self.sd = treated.train["full"].std(0) + 1e-6
        with np.load(audit_far.OUT) as stored:
            self.moved = {step: stored["embeddings"][:, j].astype(float)
                          for j, step in enumerate(audit_far.STEPS)}

    def scaled(self, x):
        return (x - self.mean) / self.sd

    def field_shift(self, reader):
        """Average change when a perched call goes farther off at equal level, over real noise."""
        here = reader(self.moved[0, self.LEVEL])
        return {m: float((reader(self.moved[m, self.LEVEL]) - here).mean()) for m in (0, 50, 100, 200)}

    def without(self, k, shifts):
        axes = np.linalg.svd(shifts, full_matrices=False)[2][:k]
        strip = lambda x: self.scaled(x) - self.scaled(x) @ axes.T @ axes
        t = self.t
        rule = t.fit(strip(t.train["full"]))
        s = rule(strip(t.sealed["full"]))
        gap = PairGap(t.contest).of(s)
        return t.compare(strip(t.train["full"]), strip(t.sealed["full"])) | {
            "share_of_gap_from_100_m": round(self.field_shift(lambda x: rule(strip(x)))[100] / gap, 3)}

    def projected(self):
        t = self.t
        shifts = np.vstack([(t.train[k] - t.train["full"]) / self.sd for k in ("air200", "air400")])
        a, b = np.random.default_rng(SEED).integers(0, len(t.corpus.who), (2, len(shifts)))
        chance = self.scaled(t.train["full"][a]) - self.scaled(t.train["full"][b])
        return {f"{k}_directions": {"distance_removed": self.without(k, shifts),
                                    "ordinary_variation_removed": self.without(k, chance)}
                for k in (0, 3, 10, 30)}

    def gauge(self, rows):
        steps = (("full", 0), ("air200", 200), ("air400", 400))
        x = np.vstack([self.scaled(self.t.train[k][rows]) for k, _ in steps])
        fitted = Ridge(alpha=1000).fit(x, np.repeat([m for _, m in steps], len(rows)))
        return lambda x: fitted.predict(self.scaled(x))

    def apparent(self):
        """A gauge of added air reads each call. Its own error in noise calibrates the answer."""
        t = self.t
        gauge = self.gauge(np.arange(len(t.corpus.who)))
        read, home = gauge(t.sealed["full"]), np.zeros(len(t.corpus.who))
        for a, b in t.folds:
            home[b] = self.gauge(a)(t.train["full"][b])
        sealed, corpus = PairGap(t.contest), PairGap(t.home)
        rule = t.audit.rules["call"]
        by_gauge, by_rule = self.field_shift(gauge), self.field_shift(rule)
        gap = sealed.of(t.audit.s)
        convert = lambda v: round(float(np.interp(v, list(by_gauge.values()), list(by_rule.values()))) / gap, 2)
        near = lambda v, w: lambda i, j: abs(v[i] - v[j]) <= w
        out = {"gauge_reading_by_true_added_metres": {m: round(v, 1) for m, v in by_gauge.items()},
               "rule_shift_by_true_added_metres": {m: round(v, 3) for m, v in by_rule.items()},
               "rule_gap_flying_minus_perched": round(gap, 3), "gauge_alone": t.contest.report(read),
               "rule_among_pairs_within_25": Contest(t.fresh, also=near(read, 25)).report(t.audit.s)}
        for name, pairs, v in (("sealed", sealed, read), ("corpus", corpus, home)):
            middle, (low, high) = pairs.of(v), pairs.interval(v)
            out[f"{name}_gauge_gap"] = [round(middle, 1), low, high]
            out[f"{name}_share_of_rule_gap_explained"] = [convert(x) for x in (middle, low, high)]
        return out


class PairGap:
    """Mean flying minus perched difference over the matched pairs."""

    def __init__(self, contest):
        self.c = contest

    def of(self, v, times=None):
        c = self.c
        w = c.w if times is None else c.w * times[c.code[c.f]] * times[c.code[c.p]]
        return float((w * (v[c.f] - v[c.p])).sum() / w.sum())

    def interval(self, v, n=2000):
        rng, size = np.random.default_rng(SEED), len(self.c.people)
        return interval([self.of(v, np.bincount(rng.integers(0, size, size), minlength=size))
                         for _ in range(n)])


class Background:
    """The planned background control, rebuilt at each recording's ordinary level."""

    def __init__(self, treated):
        self.t, self.a = treated, treated.audit
        self.shelves = [shelf(audit_ground.OUT, d) for d in (self.a.fresh, self.a.corpus)]
        self.sealed, self.train = (
            np.array([r["embedding"] for r in d], float) for d in self.shelves)

    @staticmethod
    def whole(x):
        return np.isfinite(x).all(1)

    def fit(self, x, rows):
        c, use = self.a.corpus, rows & self.whole(x)
        return Classifier().fit(x[use], c.who[use], c.slug[use], c.flying[use])

    def folded(self, train, test):
        out = np.full(len(test), np.nan)
        for a, b in self.t.folds:
            b = b[self.whole(test)[b]]
            out[b] = self.fit(train, np.isin(np.arange(len(test)), a))(test[b])
        return out

    def where_it_came_from(self):
        depth = np.array([np.median(r["quiet_below_median_db"]) if len(r["quiet_below_median_db"])
                          else np.nan for r in self.shelves[0]])
        edge = np.array([r["quiet_at_edge"].any() for r in self.shelves[0]])
        return {"db_below_recording_median": round(float(np.nanmedian(depth)), 1),
                "central_95": interval(depth),
                "share_using_first_or_last_second": round(float(edge.mean()), 3)}

    def sealed_gaps(self):
        a, every = self.a, np.ones(len(self.a.corpus.who), bool)
        known = np.array([int(i["n_calls"]) == len(i["calls"]) for i in a.corpus.items])
        contest = Contest(a.fresh, mask=self.whole(self.sealed))
        call_rule = a.rules["call"](self.sealed)
        own = self.fit(self.train, every)(self.sealed)
        alike = Contest(a.fresh, mask=self.whole(self.sealed),
                        also=lambda i, j: abs(own[i] - own[j]) <= 0.5 * np.nanstd(own))
        return {"call_rule": contest.report(call_rule), "against_call_rule": contest.gap(a.s, call_rule),
                "background_rule": contest.report(own), "against_background_rule": contest.gap(a.s, own),
                "calls_among_pairs_with_alike_background": alike.report(a.s),
                "trained_only_where_every_call_is_known": {
                    "training_recordings": int(known.sum()),
                    "background": contest.report(self.fit(self.train, known)(self.sealed)),
                    "calls": contest.report(self.fit(a.corpus.call, known)(a.fresh.call))}}

    def corpus_gaps(self):
        """Parts 2 and 3 of the bar asked of the larger corpus, out of fold."""
        a, c = self.a, self.a.corpus
        calls, out = self.folded(c.call, c.call), {}
        for name, ground in (("planned", c.quiet), ("typical", self.train)):
            contest = Contest(c, mask=self.whole(ground))
            out[name] = {"part_2": contest.gap(calls, self.folded(c.call, ground)),
                         "part_3": contest.gap(calls, self.folded(ground, ground))}
        contest = Contest(a.fresh, mask=np.isfinite(a.same))
        out["pooled_with_sealed_set"] = {
            "part_2": self.pool(contest.gap(a.s, a.same), out["planned"]["part_2"]),
            "part_3": self.pool(contest.gap(a.s, a.own), out["planned"]["part_3"])}
        return out

    @staticmethod
    def pool(*gaps):
        w = np.array([1 / g["standard_error"] ** 2 for g in gaps])
        middle, se = float(w @ [g["gap"] for g in gaps] / w.sum()), w.sum() ** -0.5
        return [round(float(v), 3) for v in (middle, middle - 1.96 * se, middle + 1.96 * se)]

    def power(self):
        """Chance of passing part 2, for a true gap of each size, from its own standard error."""
        paired = Contest(self.a.fresh, mask=np.isfinite(self.a.same))
        se = paired.gap(self.a.s, self.a.same)["standard_error"]
        return {"standard_error": se,
                "gap_needed_for_80_percent": round(float((norm.ppf(0.975) + norm.ppf(0.8)) * se), 3),
                "chance_to_pass": {str(g): round(float(norm.sf(norm.ppf(0.975) - g / se)), 2)
                                   for g in (0.1, 0.149, 0.2, 0.25)}}


def main():
    audit = Audit()
    treated = Treated(audit)
    distance = Distance(treated)
    background = Background(treated)
    results = {
        "fidelity": treated.fidelity(),
        "narrow_band": treated.compare(treated.train["narrow"], treated.sealed["narrow"]),
        "narrow_band_control_several_or_one_caller": Control(treated).run(),
        "levelled_spectrum": treated.compare(treated.train["levelled"], treated.sealed["levelled"]),
        "distance_directions": distance.projected(), "apparent_distance": distance.apparent(),
        "planned_background": background.where_it_came_from(),
        "typical_background": background.sealed_gaps(), "corpus_background": background.corpus_gaps(),
        "power_of_part_2": background.power()}
    (HERE / "audit-sound.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
