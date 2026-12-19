"""Attack 8: the 85 recordists with recordings on both sides. Are they one human with one recorder, and does the 96% need the ones who are not?"""

import json
from collections import Counter

import numpy as np
from audit0349_common import HERE, Rows
from audit0349_score import EAST, WEST, Reader, labels
from sklearn.model_selection import StratifiedGroupKFold


class BothSides:
    def __init__(self):
        self.r = r = Rows()
        self.y = labels(r.side)
        self.kept = self.y >= 0
        rows = np.flatnonzero(self.kept)
        self.west = np.full(len(self.y), np.nan)
        split = StratifiedGroupKFold(5, shuffle=True, random_state=348)
        for train, test in split.split(rows[:, None], self.y[rows], r.person[rows]):
            self.west[rows[test]] = Reader(seed=348).fit(r.heard[rows[train]], self.y[rows[train]]).west(r.heard[rows[test]])
        self.people = sorted(
            p for p in set(r.person[self.kept]) if len(set(self.y[self.kept & (r.person == p)])) == 2
        )

    def _rows(self, person, side):
        return np.flatnonzero(self.kept & (self.r.person == person) & (self.y == side))

    @staticmethod
    def _log_mean(chance):
        """One chance for several recordings, averaged the author's way: on the log scale, West and East renormalised."""
        a = np.exp(np.mean(np.log(np.clip(chance, 1e-9, 1))))
        b = np.exp(np.mean(np.log(np.clip(1 - chance, 1e-9, 1))))
        return a / (a + b)

    def _share(self, people, rng, draws=2000):
        gap = np.array(
            [self._log_mean(self.west[self._rows(p, WEST)]) - self._log_mean(self.west[self._rows(p, EAST)]) for p in people]
        )
        if not len(gap):
            return None
        again = (rng.choice(gap, (draws, len(gap))) > 0).mean(1)
        return {
            "recordists": len(gap),
            "western_recordings_score_more_western": [round(float(v), 3) for v in (np.mean(gap > 0), *np.percentile(again, [2.5, 97.5]))],
            "mean_gap": round(float(gap.mean()), 3),
        }

    def who_they_are(self):
        r, out = self.r, Counter()
        self.kind = {}
        for p in self.people:
            w, e = self._rows(p, WEST), self._rows(p, EAST)
            accounts_w, accounts_e = set(r.account[w]), set(r.account[e])
            shared = accounts_w & accounts_e
            one = [a for a in shared]
            same_format = bool(set(r.format[w]) & set(r.format[e]))
            years = min(abs(int(a) - int(b)) for a in r.year[w] for b in r.year[e])
            self.kind[p] = {
                "accounts": len(accounts_w | accounts_e),
                "one_account_on_both_sides": bool(one),
                "same_format_on_both_sides": same_format,
                "same_archive_on_both_sides": bool(set(r.archive[w]) & set(r.archive[e])),
                "within_two_years": years <= 2,
                "recordings": len(w) + len(e),
            }
            for key, value in self.kind[p].items():
                if isinstance(value, bool) and value:
                    out[key] += 1
            out["more_than_one_account"] += self.kind[p]["accounts"] > 1
        return {"recordists_on_both_sides": len(self.people)} | dict(out)

    def scored(self):
        rng = np.random.default_rng(0)
        k = self.kind
        groups = {
            "all of them": self.people,
            "one account with recordings on both sides": [p for p in self.people if k[p]["one_account_on_both_sides"]],
            "no account on both sides (joined by name or by turning up together)": [
                p for p in self.people if not k[p]["one_account_on_both_sides"]
            ],
            "one account, same file format, within two years": [
                p for p in self.people if k[p]["one_account_on_both_sides"] and k[p]["same_format_on_both_sides"] and k[p]["within_two_years"]
            ],
        }
        return {name: self._share(people, rng) for name, people in groups.items()}

    def one_account_only(self):
        """The same question asked of recordings from one account at a time, so nothing rests on joining names."""
        r, rng, gaps = self.r, np.random.default_rng(1), []
        for account in sorted(set(r.account[self.kept])):
            mine = self.kept & (r.account == account)
            if len(set(self.y[mine])) < 2:
                continue
            w, e = np.flatnonzero(mine & (self.y == WEST)), np.flatnonzero(mine & (self.y == EAST))
            same = set(r.format[w]) & set(r.format[e])
            gaps.append(
                (
                    self._log_mean(self.west[w]) - self._log_mean(self.west[e]),
                    bool(same),
                    float(np.mean(self.west[w] > 0.5)),
                    float(np.mean(self.west[e] > 0.5)),
                )
            )
        gap = np.array([g[0] for g in gaps])
        again = (rng.choice(gap, (2000, len(gap))) > 0).mean(1)
        return {
            "accounts_with_recordings_on_both_sides": len(gap),
            "western_recordings_score_more_western": [round(float(v), 3) for v in (np.mean(gap > 0), *np.percentile(again, [2.5, 97.5]))],
            "their_western_recordings_called_west": round(float(np.mean([g[2] for g in gaps])), 3),
            "their_eastern_recordings_called_west": round(float(np.mean([g[3] for g in gaps])), 3),
            "everyone_elses_western_recordings_called_west": self._others(WEST),
            "everyone_elses_eastern_recordings_called_west": self._others(EAST),
        }

    def _others(self, side):
        r = self.r
        rows = self.kept & (self.y == side) & ~np.isin(r.person, self.people)
        people = {}
        for p, w in zip(r.person[rows], self.west[rows]):
            people.setdefault(p, []).append(w > 0.5)
        return round(float(np.mean([np.mean(v) for v in people.values()])), 3)


if __name__ == "__main__":
    both, results = BothSides(), {}
    results["who_they_are"] = both.who_they_are()
    results["by_recordist"] = both.scored()
    results["by_account"] = both.one_account_only()
    (HERE / "bothsides.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))
