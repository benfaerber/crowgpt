"""Attack 5: the twin test. Is the donor the donor, is each twin scored by a model that never saw who is asked about, and could the background check have failed?"""

import json
import sys

import numpy as np
from audit0349_common import HERE, STUDY, Rows
from audit0349_score import EAST, WEST, Judge, Reader, Splits, labels
from sklearn.model_selection import StratifiedGroupKFold


class Strata:
    """Chance that a western row outscores an eastern one, taken inside each value of what is held fixed, then averaged."""

    def __init__(self, asked, fixed, who, draws=300):
        self.asked, self.fixed, self.who, self.draws = asked, fixed, who, draws

    def ranked(self, west):
        parts = []
        for side in (WEST, EAST):
            rows = self.fixed == side
            parts.append(Judge(self.asked[rows], self.who[rows], draws=self.draws, seed=side).ranked(west[rows]))
        return {"fixed_west": parts[0], "fixed_east": parts[1], "average": round((parts[0][0] + parts[1][0]) / 2, 3)}


class TwinCheck:
    def __init__(self):
        self.r = r = Rows()
        self.y = labels(r.side)
        self.kept = self.y >= 0
        self.has = np.isfinite(r.twin_heard).all(1) & (r.twin_donor >= 0)
        donor = np.maximum(r.twin_donor, 0)
        self.donor = donor
        self.donor_y = np.where(self.has, self.y[donor], -1)
        self.donor_person = np.where(self.has, r.person[donor], "")
        self.sided = self.has & self.kept & (self.donor_y >= 0)

    def mapping(self):
        """Is the stored twin made of the calls of the recording 0349 says it is?"""
        r = self.r
        sys.path.insert(0, str(STUDY))
        import fingerprints  # noqa: F401

        from measure import jobs

        first = {job["id"]: job["donors"][0]["id"] for job in jobs()}
        rows = np.flatnonzero(self.has)
        again = np.array([first.get(int(r.ids[i]), -1) for i in rows])
        centred = r.heard - r.heard.mean(0)
        unit = centred / np.linalg.norm(centred, axis=1, keepdims=True)
        twin = r.twin_heard[rows] - r.heard.mean(0)
        twin /= np.linalg.norm(twin, axis=1, keepdims=True)
        alike = twin @ unit.T
        rng = np.random.default_rng(0)
        other = rng.integers(0, len(unit), len(rows))
        nearest = alike.argmax(1)
        rank = (alike > alike[np.arange(len(rows)), self.donor[rows]][:, None]).sum(1)
        return {
            "twins": len(rows),
            "donor_is_the_first_donor_when_the_jobs_are_drawn_again": int((again == r.ids[self.donor[rows]]).sum()),
            "median_likeness_to_donors_own_calls": round(float(np.median(alike[np.arange(len(rows)), self.donor[rows]])), 3),
            "median_likeness_to_hosts_own_calls": round(float(np.median(alike[np.arange(len(rows)), rows])), 3),
            "median_likeness_to_a_random_recording": round(float(np.median(alike[np.arange(len(rows)), other])), 3),
            "donor_is_the_most_alike_of_all_8759": round(float((nearest == self.donor[rows]).mean()), 3),
            "donor_among_the_ten_most_alike": round(float((rank < 10).mean()), 3),
            "host_is_the_most_alike": round(float((nearest == rows).mean()), 3),
            "donor_and_host_same_recordist": int((self.donor_person[rows] == r.person[rows]).sum()),
            "donor_and_host_same_archive": round(float((r.archive[self.donor[rows]] == r.archive[rows]).mean()), 3),
        }

    def _models(self, x, seed, make=None):
        """One model per fold of the author's splitter, and each recordist's fold."""
        make = make or (lambda: Reader(seed=348))
        r, rows = self.r, np.flatnonzero(self.kept)
        split = StratifiedGroupKFold(5, shuffle=True, random_state=seed)
        fold, models = {}, []
        for k, (train, test) in enumerate(split.split(rows[:, None], self.y[rows], r.person[rows])):
            models.append(make().fit(x[rows[train]], self.y[rows[train]]))
            fold |= {p: k for p in r.person[rows[test]]}
        return models, fold

    def scored(self, x=None, twins=None, seed=348, make=None):
        """Voice by the model that never saw the donor's recordist, background by the one that never saw the host's."""
        r = self.r
        x = r.heard if x is None else x
        twins = r.twin_heard if twins is None else twins
        models, fold = self._models(x, seed, make)
        rows = np.flatnonzero(self.sided)
        host_fold = np.array([fold[p] for p in r.person[rows]])
        donor_fold = np.array([fold[p] for p in self.donor_person[rows]])
        by_host, by_donor = np.empty(len(rows)), np.empty(len(rows))
        for k, model in enumerate(models):
            west = model.west(twins[rows])
            by_host[host_fold == k] = west[host_fold == k]
            by_donor[donor_fold == k] = west[donor_fold == k]
        host_y, donor_y = self.y[rows], self.donor_y[rows]
        both = host_fold == donor_fold
        return {
            "twins": len(rows),
            "voice": Strata(donor_y, host_y, self.donor_person[rows]).ranked(by_donor),
            "background": Strata(host_y, donor_y, r.person[rows]).ranked(by_host),
            "voice_if_scored_by_the_hosts_model_as_0348_did": Strata(donor_y, host_y, self.donor_person[rows]).ranked(by_host),
            "neither_seen": int(both.sum()),
            "voice_neither_seen": Strata(donor_y[both], host_y[both], self.donor_person[rows][both]).ranked(by_donor[both]),
        }

    def power(self):
        """Models taught on purpose to find the host in a twin. If they cannot, the background check could not have failed."""
        r, rows = self.r, np.flatnonzero(self.sided)
        host_y, donor_y = self.y[rows], self.donor_y[rows]
        host, donor_person = r.person[rows], self.donor_person[rows]
        strata = lambda west: Strata(host_y, donor_y, host).ranked(west)  # noqa: E731
        out = {}
        splits = Splits(host, host_y, seed=0)
        for name, x in (
            ("taught on twins to name the host's side", r.twin_heard[rows]),
            ("the same, on the twin less its donor's own fingerprint", r.twin_heard[rows] - r.heard[self.donor[rows]]),
            ("the same, shown the host's quiet gaps instead (what it could do with the bed at full level)", r.gaps[rows]),
        ):
            out[name] = strata(splits.held_out(x, host_y))
        gap_models, fold = self._models(r.gaps, 348)
        host_fold = np.array([fold[p] for p in host])
        west = np.empty(len(rows))
        for k, model in enumerate(gap_models):
            west[host_fold == k] = model.west(r.twin_heard[rows][host_fold == k])
        out["taught on real quiet gaps, shown the twins"] = strata(west)
        out["how far the bed moves a twin"] = self._moved(rows)
        return out

    def _moved(self, rows):
        """Twins that borrowed the same donor recording differ only in host: how alike are they, against twins of different donors?"""
        r = self.r
        centred = r.twin_heard[rows] - r.heard.mean(0)
        unit = centred / np.linalg.norm(centred, axis=1, keepdims=True)
        donor = self.donor[rows]
        order = np.argsort(donor, kind="stable")
        same = [(a, b) for a, b in zip(order[:-1], order[1:]) if donor[a] == donor[b]]
        rng = np.random.default_rng(0)
        a, b = np.array(same).T
        other = rng.permutation(len(rows))[: len(a)]
        return {
            "pairs_of_twins_sharing_a_donor": len(same),
            "median_likeness_same_donor_different_host": round(float(np.median((unit[a] * unit[b]).sum(1))), 3),
            "median_likeness_different_donor": round(float(np.median((unit[a] * unit[other]).sum(1))), 3),
        }


if __name__ == "__main__":
    check, results = TwinCheck(), {}
    results["mapping"] = check.mapping()
    results["authors_folds_my_scoring"] = check.scored()
    results["other_fold_seeds_voice_and_background_averages"] = [
        [s["voice"]["average"], s["background"]["average"]] for s in (check.scored(seed=k) for k in range(4))
    ]
    results["power_of_the_background_check"] = check.power()
    (HERE / "twins.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))
