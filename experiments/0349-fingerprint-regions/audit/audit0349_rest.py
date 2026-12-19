"""Attack 9: the README's other figures with the audit's own code, and four loose ends.

The loose ends: how much of a recording's own quiet background can be read from its calls' fingerprint at all,
where along the map a model taught only on the two coasts puts everyone between, whether the score needs calls the
shipped call-type model does not type as a plain caw, and which states straddle the line.
"""

import json
import sys
from collections import Counter, defaultdict

import numpy as np
from audit0349_common import HERE, STUDY, Rows
from audit0349_line import my_region
from audit0349_score import EAST, WEST, Judge, Reader, Splits, labels
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.model_selection import GroupKFold, StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED = 348


class ManyWay:
    """Balanced accuracy over any number of classes, a recordist's rows sharing one vote in each class."""

    def __init__(self, x, y, person):
        rows = y >= 0
        self.x, self.y, self.person = x[rows], y[rows], person[rows]

    def score(self):
        guess = np.full(len(self.y), -1)
        split = StratifiedGroupKFold(5, shuffle=True, random_state=SEED)
        for train, test in split.split(self.x, self.y, self.person):
            model = make_pipeline(
                PCA(64, random_state=SEED), StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=3000)
            ).fit(self.x[train], self.y[train])
            guess[test] = model.predict(self.x[test])
        recall = []
        for c in sorted(set(self.y)):
            votes = defaultdict(list)
            for p, g in zip(self.person[self.y == c], guess[self.y == c]):
                votes[p].append(g == c)
            recall.append(np.mean([np.mean(v) for v in votes.values()]))
        return round(float(np.mean(recall)), 3)


class Rest:
    def __init__(self):
        self.r = r = Rows()
        self.y = labels(r.side)
        self.kept = self.y >= 0
        self.rows = np.flatnonzero(self.kept)
        self.west, self.gaps_by_calls = self._authors_folds(r.heard, also=r.gaps)
        self.region = np.array([my_region(a, b) for a, b in zip(r.lat, r.lng)])

    def _authors_folds(self, x, y=None, also=None):
        y = self.y if y is None else y
        r, rows = self.r, self.rows
        west, extra = np.full(len(y), np.nan), np.full(len(y), np.nan)
        split = StratifiedGroupKFold(5, shuffle=True, random_state=SEED)
        for train, test in split.split(rows[:, None], y[rows], r.person[rows]):
            model = Reader(seed=SEED).fit(x[rows[train]], y[rows[train]])
            west[rows[test]] = model.west(x[rows[test]])
            if also is not None:
                extra[rows[test]] = model.west(also[rows[test]])
        return west, extra

    def _judge(self, west, rows=None, draws=500):
        rows = self.kept if rows is None else rows
        judge = Judge(self.y[rows], self.r.person[rows], draws=draws)
        return {"balanced": judge.balanced(west[rows]), "ranked": judge.ranked(west[rows])}

    def one_recordist(self):
        """Everything a recordist uploaded on one side folded into one guess, chances averaged on the log scale."""
        r, units = self.r, defaultdict(list)
        for i in self.rows:
            units[r.person[i], self.y[i]].append(self.west[i])
        right = {WEST: [], EAST: []}
        for (_, side), chances in units.items():
            c = np.clip(np.array(chances), 1e-9, 1 - 1e-9)
            right[side].append((np.mean(np.log(c)) > np.mean(np.log(1 - c))) == (side == WEST))
        return round(float((np.mean(right[WEST]) + np.mean(right[EAST])) / 2), 3)

    def readme_figures(self):
        r = self.r
        three = np.array([{"West": 0, "East": 1, "Pacific Northwest": 2}.get(s, -1) for s in r.side])
        gaps = self._authors_folds(r.gaps)[0]
        rng = np.random.default_rng(0)
        people = sorted(set(r.person[self.kept]))
        mine = {p: Counter(self.y[self.kept & (r.person == p)]).most_common(1)[0][0] for p in people}
        dealt = dict(zip(people, rng.permutation([mine[p] for p in people])))
        shuffled = np.array([dealt.get(p, -1) if k else -1 for p, k in zip(r.person, self.kept)])
        west = self._authors_folds(r.heard, shuffled)[0]
        judge = Judge(shuffled[self.kept], r.person[self.kept], draws=300)
        return {
            "one_recording": self._judge(self.west),
            "one_recordist_balanced": self.one_recordist(),
            "three_sides_balanced": ManyWay(r.heard, three, r.person).score(),
            "six_pieces_balanced": ManyWay(r.heard, r.piece, r.person).score(),
            "quiet_gaps": self._judge(gaps),
            "model_taught_on_calls_shown_the_gaps": self._judge(self.gaps_by_calls),
            "labels_dealt_among_recordists": judge.balanced(west[self.kept]),
        }

    def across_archives(self):
        r, out = self.r, {}
        for source, target in (("A", "B"), ("B", "A")):
            elsewhere = {a: set(r.person[r.archive != a]) for a in (source, target)}
            train = self.kept & (r.archive == source) & ~np.isin(r.person, list(elsewhere[source]))
            test = self.kept & (r.archive == target) & ~np.isin(r.person, list(elsewhere[target]))
            west = np.full(len(self.y), np.nan)
            west[test] = Reader(seed=SEED).fit(r.heard[train], self.y[train]).west(r.heard[test])
            out[f"taught_on_{source}_scored_on_{target}"] = self._judge(west, test)
        return out

    def xeno_canto(self):
        sys.path.insert(0, str(STUDY))
        from fingerprints import XenoHeard

        outside, r = XenoHeard(), self.r
        y = labels(outside.side)
        rows = y >= 0
        west = Reader(seed=SEED).fit(r.heard[self.kept], self.y[self.kept]).west(outside.heard[rows])
        judge = Judge(y[rows], outside.person[rows], draws=1000)
        return {
            "recordings": int(rows.sum()),
            "recordists_west_east": [len(set(outside.person[rows][y[rows] == k])) for k in (WEST, EAST)],
            "balanced": judge.balanced(west),
            "ranked": judge.ranked(west),
            "recall_west_east": judge.recall(west),
        }

    def signature(self):
        """How much of a recording's quiet-gap fingerprint (its 8 strongest directions) a straight line can read from a
        call fingerprint, on recordists the line never saw: from the recording's own calls, from a twin about its host,
        and from a twin about its donor."""
        r = self.r
        has = np.isfinite(r.twin_heard).all(1) & (r.twin_donor >= 0)
        rows = np.flatnonzero(has)
        donor = r.twin_donor[rows]
        target = PCA(8, random_state=0).fit(r.gaps)
        calls = PCA(64, random_state=0).fit(r.heard)

        def read(x, about, group_a, group_b):
            t = target.transform(r.gaps[about])
            z = calls.transform(x)
            code = np.unique(group_a, return_inverse=True)[1]
            left, total = 0.0, 0.0
            for train, test in GroupKFold(5).split(z, groups=code):
                train = train[~np.isin(group_b[train], group_b[test]) & ~np.isin(group_a[train], group_b[test]) & ~np.isin(group_b[train], group_a[test])]
                model = make_pipeline(StandardScaler(), Ridge(100.0)).fit(z[train], t[train])
                left += ((t[test] - model.predict(z[test])) ** 2).sum()
                total += ((t[test] - t[train].mean(0)) ** 2).sum()
            return round(float(1 - left / total), 3)

        host, giver = r.person[rows], r.person[donor]
        return {
            "own_calls_about_own_gaps": read(r.heard[rows], rows, host, host),
            "twin_about_its_hosts_gaps": read(r.twin_heard[rows], rows, host, giver),
            "twin_about_its_donors_gaps": read(r.twin_heard[rows], donor, giver, host),
            "donors_own_calls_about_the_hosts_gaps (nothing shared; should be nought)": read(r.heard[donor], rows, host, giver),
        }

    def taught_on_the_coasts(self):
        """A model that saw only California and the Northeast: its chance of West for everyone else, by longitude."""
        r = self.r
        train = self.kept & np.isin(self.region, ("California", "Northeast"))
        test = self.kept & ~train & ~np.isin(r.person, r.person[train])
        model = Reader().fit(r.heard[train], self.y[train])
        west = model.west(r.heard)
        own = np.where(train, self.west, np.nan)
        out = {
            "california_recordists_by_the_ordinary_held_out_model": self._band(own, train & (self.region == "California")),
            "northeast_recordists_by_the_ordinary_held_out_model": self._band(own, train & (self.region == "Northeast")),
        }
        edges = [-121, -114, -110, -106, -102, -97, -94, -90, -85, -80, -50]
        for a, b in zip(edges[:-1], edges[1:]):
            out[f"{a} to {b}"] = self._band(west, test & (r.lng >= a) & (r.lng < b))
        return out

    def _band(self, west, rows):
        people = defaultdict(list)
        for p, w in zip(self.r.person[rows], west[rows]):
            people[p].append(w)
        mean = np.array([np.mean(v) for v in people.values()])
        return {"recordists": len(mean), "mean_chance_of_west": round(float(mean.mean()), 3), "called_west": round(float((mean > 0.5).mean()), 3)}

    def plain_caws(self):
        """Recordings whose confident crow detections the shipped call-type model types mostly as a plain call, taught and scored alone."""
        sys.path.insert(0, str(STUDY))
        import fingerprints  # noqa: F401

        from extract import Detections

        found, r = Detections(), self.r
        plain = np.array([found.mostly_plain(int(i)) for i in r.ids])
        out = {"share_typed_plain_west_east": [round(float(plain[self.kept & (self.y == k)].mean()), 3) for k in (WEST, EAST)]}
        for name, rows in (("typed plain", self.kept & plain), ("not typed plain", self.kept & ~plain)):
            y, person = self.y[rows], r.person[rows]
            west = Splits(person, y, seed=0).held_out(r.heard[rows], y)
            judge = Judge(y, person, draws=300)
            out[name] = {
                "recordings_west_east": [int((y == k).sum()) for k in (WEST, EAST)],
                "balanced": judge.balanced(west),
                "ranked": judge.ranked(west),
            }
        return out

    def straddling_states(self):
        r, both = self.r, {}
        for state in sorted(set(r.state[self.kept])):
            mine = self.kept & (r.state == state)
            count = [len(set(r.person[mine & (self.y == k)])) for k in (WEST, EAST)]
            if min(count) > 0:
                both[state or "(no state named)"] = count
        return both


if __name__ == "__main__":
    rest, results = Rest(), {}
    results["readme_figures"] = rest.readme_figures()
    results["across_archives"] = rest.across_archives()
    results["xeno_canto"] = rest.xeno_canto()
    results["how_much_of_the_quiet_background_a_call_fingerprint_holds"] = rest.signature()
    results["taught_on_california_and_the_northeast"] = rest.taught_on_the_coasts()
    results["plain_caws"] = rest.plain_caws()
    results["recordists_west_and_east_in_states_on_both_sides"] = rest.straddling_states()
    (HERE / "rest.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))
