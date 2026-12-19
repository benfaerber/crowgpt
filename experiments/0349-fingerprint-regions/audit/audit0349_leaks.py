"""Attack 2: what a recordist-grouped fold would miss. Copies under two names, one human under two ids, shared outings, shared places."""

import json
import sys
from collections import defaultdict

import numpy as np
from audit0349_common import HERE, STUDY, Rows
from audit0349_score import Judge, Reader, Splits, labels

SEEDS = 6
ALIKE = 0.8
COPY = 0.9
LIKELY = 0.7
SAME_LENGTH = 0.2
SAME_CALLS = 0.75


def kilometres(lat1, lng1, lat2, lng2):
    a, b, c, d = (np.radians(v) for v in (lat1, lng1, lat2, lng2))
    h = np.sin((c - a) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((d - b) / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


class Union:
    def __init__(self, items):
        self.parent = {i: i for i in items}

    def find(self, i):
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def join(self, a, b):
        self.parent[self.find(a)] = self.find(b)

    def groups(self, items):
        return np.array([self.find(i) for i in items])


class Traces:
    """Loudness every 10 ms of each whole file, as 0326 stored it; two files match when one's middle 20 s lies somewhere in the other."""

    PIECE = 2000

    def __init__(self, ids):
        sys.path.insert(0, str(STUDY))
        import fingerprints  # noqa: F401  puts 0326 on the path

        from measure import extracted

        cut = extracted()
        self.trace = {int(i): np.asarray(cut[int(i)]["trace"], dtype="f8") for i in ids}

    def match(self, i, j):
        a, b = sorted((self.trace[int(i)], self.trace[int(j)]), key=len)
        if len(a) < 300:
            return 0.0
        at = max(0, (len(a) - self.PIECE) // 2)
        piece = a[at : at + self.PIECE]
        piece = (piece - piece.mean()) / (piece.std() + 1e-9)
        n = len(piece)
        if len(b) < n:
            return 0.0
        size = int(2 ** np.ceil(np.log2(len(b) + n)))
        cross = np.fft.irfft(np.conj(np.fft.rfft(piece, size)) * np.fft.rfft(b, size), size)[: len(b) - n + 1]
        total, square = np.r_[0, np.cumsum(b)], np.r_[0, np.cumsum(b**2)]
        mean = (total[n:] - total[:-n]) / n
        spread = np.sqrt(np.maximum((square[n:] - square[:-n]) / n - mean**2, 1e-6))
        return float(np.max(cross / (n * spread)))


class Leaks:
    def __init__(self):
        self.r = r = Rows()
        self.y = labels(r.side)
        self.kept = self.y >= 0
        centred = r.heard - r.heard.mean(0)
        self.unit = centred / np.linalg.norm(centred, axis=1, keepdims=True)
        self.traces = Traces(r.ids)

    def candidate_pairs(self):
        """Pairs of different recordists that sound alike to BirdNET, were made within 50 km and 30 days, or whose files are the same length."""
        r = self.r
        alike = self.unit @ self.unit.T
        other = r.person[:, None] != r.person[None]
        pairs = set(zip(*np.where(np.triu(other & (alike > ALIKE), 1))))
        self.by_sound = len(pairs)
        self.near = set()
        for i in range(len(r.ids)):
            away = kilometres(r.lat[i], r.lng[i], r.lat[i + 1 :], r.lng[i + 1 :])
            other = r.person[i + 1 :] != r.person[i]
            near = other & (away < 50) & (np.abs(r.day[i + 1 :] - r.day[i]) <= 30)
            same_length = other & (np.abs(r.seconds[i + 1 :] - r.seconds[i]) < SAME_LENGTH) & (r.seconds[i] < 119.5)
            self.near |= {(i, int(j) + i + 1) for j in np.flatnonzero(near)}
            pairs |= {(i, int(j) + i + 1) for j in np.flatnonzero(near | same_length)}
        return sorted(pairs), alike

    def copies(self):
        """A copy: loudness traces that match above 0.9, files of one length, fingerprints alike above 0.75.

        The trace alone is not enough: a three-second file matches a stretch of some longer one by chance, and such
        pairs sit thousands of kilometres and years apart.
        """
        r = self.r
        pairs, alike = self.candidate_pairs()
        score = np.array([self.traces.match(r.ids[i], r.ids[j]) for i, j in pairs])
        near = np.array([pair in self.near for pair in pairs])
        pairs = np.array(pairs)
        i, j = pairs.T
        real = (score > COPY) & (alike[i, j] > SAME_CALLS) & (np.abs(r.seconds[i] - r.seconds[j]) < SAME_LENGTH)
        self.copy_pairs = pairs[real]
        self.likely_pairs = pairs[real | (near & (score > LIKELY))]
        i, j = self.copy_pairs.T
        away = kilometres(r.lat[i], r.lng[i], r.lat[j], r.lng[j])
        apart = np.abs(r.day[i] - r.day[j])
        return {
            "pairs_compared": len(pairs),
            "of_them_alike_to_birdnet": self.by_sound,
            "of_them_within_50_km_and_30_days": int(near.sum()),
            "trace_match_above_0.9": int((score > COPY).sum()),
            "of_those_the_same_length_with_fingerprints_alike": int(real.sum()),
            "of_those_a_file_under_10_s_matching_a_longer_one": int(
                ((score > COPY) & ~real & (np.minimum(r.seconds[pairs[:, 0]], r.seconds[pairs[:, 1]]) < 10)).sum()
            ),
            "near_pairs_with_trace_match_above_0.7": int((near & (score > LIKELY)).sum()),
            "of_the_copies": {
                "across_archives": int((r.archive[i] != r.archive[j]).sum()),
                "outside_the_authors_search": int((~((away < 5) | ((away < 50) & (apart <= 2)))).sum()),
                "on_different_sides": int((r.side[i] != r.side[j]).sum()),
                "kilometres_apart": [round(float(v), 1) for v in away],
                "days_apart": [int(v) for v in apart],
                "fingerprint_likeness": [round(float(v), 2) for v in alike[i, j]],
                "file_seconds": [[round(float(r.seconds[a]), 1), round(float(r.seconds[b]), 1)] for a, b in self.copy_pairs],
            },
        }

    def stricter_people(self):
        """Recordists joined when they share a copy, one day within 1 km, or a spot within 200 m on any day."""
        r = self.r
        union = Union(set(r.person))
        for i, j in self.likely_pairs:
            union.join(r.person[i], r.person[j])
        joined = {"by_copy": len(self.likely_pairs), "by_day": 0, "by_spot": 0}
        for i in range(len(r.ids)):
            away = kilometres(r.lat[i], r.lng[i], r.lat[i + 1 :], r.lng[i + 1 :])
            other = r.person[i + 1 :] != r.person[i]
            day = other & (away < 1) & (r.day[i + 1 :] == r.day[i])
            spot = other & (away < 0.2)
            joined["by_day"] += int(day.sum())
            joined["by_spot"] += int(spot.sum())
            for j in np.flatnonzero(day | spot):
                union.join(r.person[i], r.person[int(j) + i + 1])
        self.strict = union.groups(r.person)
        outing = Union(set(r.person))
        for i in range(len(r.ids)):
            away = kilometres(r.lat[i], r.lng[i], r.lat[i + 1 :], r.lng[i + 1 :])
            same = (r.person[i + 1 :] != r.person[i]) & (away < 10) & (np.abs(r.day[i + 1 :] - r.day[i]) <= 1)
            for j in np.flatnonzero(same):
                outing.join(self.strict[i], self.strict[int(j) + i + 1])
        self.outings = outing.groups(self.strict)
        return joined | {
            "recordists": len(set(r.person)),
            "stricter_people": len(set(self.strict)),
            "people_and_outings": len(set(self.outings)),
            "largest_outing_group_recordings": int(np.unique(self.outings, return_counts=True)[1].max()),
        }

    def scored(self, group, keep=None, seeds=SEEDS):
        """Mean over my fold seeds; folds by `group`, scoring by the author's recordists throughout."""
        r = self.r
        rows = self.kept if keep is None else self.kept & keep
        x, y, person = r.heard[rows], self.y[rows], r.person[rows]
        found = []
        for seed in range(seeds):
            west = Splits(group[rows], y, seed=seed).held_out(x, y)
            judge = Judge(y, person, draws=200)
            found.append((judge.balanced(west), judge.ranked(west)))
        balanced = np.array([f[0] for f in found])
        ranked = np.array([f[1] for f in found])
        return {
            "recordings": int(rows.sum()),
            "balanced": [round(float(v), 3) for v in balanced.mean(0)],
            "ranked": [round(float(v), 3) for v in ranked.mean(0)],
            "balanced_run_to_run": round(float(balanced[:, 0].std()), 4),
        }

    def without_copies(self):
        drop = np.zeros(len(self.r.ids), bool)
        drop[self.likely_pairs[:, 1]] = True
        return ~drop

    def places(self, degrees_lat, degrees_lng, seeds=3):
        """Whole map blocks held out: no recording from a held-out block, and nobody who recorded in one, is trained on."""
        r = self.r
        block = np.array([f"{int(np.floor(a / degrees_lat))}:{int(np.floor(b / degrees_lng))}" for a, b in zip(r.lat, r.lng)])
        rows = self.kept
        x, y, person, block = r.heard[rows], self.y[rows], r.person[rows], block[rows]
        found = []
        for seed in range(seeds):
            names = sorted(set(block))
            order = np.random.default_rng(seed).permutation(len(names))
            fold = {names[k]: n % 5 for n, k in enumerate(order)}
            of = np.array([fold[b] for b in block])
            west = np.full(len(y), np.nan)
            for k in range(5):
                test = of == k
                train = ~test & ~np.isin(person, person[test])
                west[test] = Reader().fit(x[train], y[train]).west(x[test])
            judge = Judge(y, person, draws=200)
            found.append((judge.balanced(west), judge.ranked(west)))
        return {
            "blocks": len(set(block)),
            "balanced": [round(float(v), 3) for v in np.mean([f[0] for f in found], 0)],
            "ranked": [round(float(v), 3) for v in np.mean([f[1] for f in found], 0)],
        }


if __name__ == "__main__":
    leaks, results = Leaks(), {}
    results["copies"] = leaks.copies()
    results["people"] = leaks.stricter_people()
    results["as_the_author_grouped"] = leaks.scored(leaks.r.person)
    results["copies_and_near_pairs_matching_above_0.7_dropped"] = leaks.scored(leaks.r.person, leaks.without_copies())
    results["stricter_people"] = leaks.scored(leaks.strict)
    results["people_and_outings_together"] = leaks.scored(leaks.outings)
    results["blocks_2_by_2.5_degrees_held_out"] = leaks.places(2, 2.5)
    results["blocks_5_by_5_degrees_held_out"] = leaks.places(5, 5)
    (HERE / "leaks.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))
