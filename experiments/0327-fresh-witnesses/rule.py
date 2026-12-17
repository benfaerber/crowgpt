"""Choose and freeze a flying-against-perched rule on corpus recordings only.

  nice -n 10 pipelines/representation/.venv-birdnet/bin/python rule.py
"""

import hashlib
import json
import os
import pickle
import sys
import warnings
from dataclasses import dataclass
from itertools import product
from pathlib import Path

os.environ.update(CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
sys.path.insert(0, str(Path(__file__).resolve().parent))
warnings.filterwarnings("ignore", category=RuntimeWarning)

import numpy as np  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.model_selection import GroupKFold  # noqa: E402

from labels import Sample  # noqa: E402
from witnesses import HERE, OUT  # noqa: E402

ITEMS = OUT / "items"
CALIPER = 6.0
FEATURES = ("prosody", "measures", "embedding", "both")
STRENGTHS = (0.001, 0.01, 0.1)


class Table:
    """Recordings with their averaged calls and averaged background."""

    def __init__(self, rows):
        self.rows, self.lost = [], {}
        seen = set()
        for row in rows:
            path = ITEMS / f"{row['source']}-{row['ref']}.npz"
            item = dict(np.load(path, allow_pickle=False)) if path.exists() else {"error": "no audio"}
            reason = str(item["error"]) if "error" in item else None
            if reason is None and str(item["digest"]) in seen:
                reason = "duplicate audio"
            if reason:
                self.lost[reason] = self.lost.get(reason, 0) + 1
                continue
            seen.add(str(item["digest"]))
            self.rows.append(row | {"item": item})
        self.digests = seen

    def without(self, digests):
        keep = [r for r in self.rows if str(r["item"]["digest"]) not in digests]
        self.lost["audio also in the fresh set"] = len(self.rows) - len(keep)
        self.rows = keep
        return self

    def subset(self, mask):
        part = Table([])
        part.rows = [r for r, keep in zip(self.rows, mask) if keep]
        return part

    def column(self, name):
        return np.array([r[name] for r in self.rows])

    @property
    def flying(self):
        return (self.column("motion") == "F").astype(int)

    @property
    def height(self):
        return np.array([np.median(r["item"]["height"]) for r in self.rows])

    @property
    def nuisance(self):
        return np.column_stack([self.height, [float(r["item"]["several"]) for r in self.rows]])

    def features(self, kind, sound="call"):
        prefix = "" if sound == "call" else "quiet_"

        def mean(item, name, width):
            part = item.get(prefix + name)
            return part.mean(0) if part is not None and len(part) else np.full(width, np.nan)

        measures = np.array([mean(r["item"], "measures", 44) for r in self.rows], float)
        embedding = np.array([mean(r["item"], "embeddings", 1024) for r in self.rows], float)
        return {"prosody": measures[:, :15], "measures": measures, "embedding": embedding,
                "both": np.hstack([measures, embedding])}[kind]


def balance(table):
    """Equal weight to the classes inside each species, and to each person inside those."""
    who, slug, y = table.column("who"), table.column("slug"), table.flying
    weight = np.zeros(len(y))
    for s in set(slug):
        cells = [(slug == s) & (y == c) for c in (0, 1)]
        if not all(c.any() for c in cells):
            continue
        for cell in cells:
            people = {p: (cell & (who == p)).sum() for p in set(who[cell])}
            share = np.array([1 / people[p] / len(people) for p in who[cell]])
            weight[cell] = share * sum(c.sum() for c in cells) / 2
    return weight


class Ranking:
    """Chance a flying recording outscores a perched one: same species, similar height."""

    def __init__(self, table, caliper=CALIPER, same_person=None):
        self.who = table.column("who")
        self.y = table.flying
        slug, height = table.column("slug"), table.height
        self.allowed = slug[:, None] == slug[None]
        if caliper is not None:
            self.allowed &= np.abs(height[:, None] - height[None]) <= caliper
        if same_person is not None:
            self.allowed &= (self.who[:, None] == self.who[None]) == same_person
        cell = np.array([f"{w}|{s}" for w, s in zip(self.who, slug)])
        self.same_cell = cell[:, None] == cell[None]
        self.people, self.index = np.unique(self.who, return_inverse=True)

    def _pairs(self, y):
        share = 1 / np.maximum((self.same_cell & (y[:, None] == y[None])).sum(1), 1)
        return self.allowed & (y[:, None] == 1) & (y[None] == 0), share

    def people_used(self):
        pairs, _ = self._pairs(self.y)
        return (len(set(self.who[pairs.any(1)])), len(set(self.who[pairs.any(0)])),
                int(pairs.any(1).sum()), int(pairs.any(0).sum()))

    def score(self, s, y=None, times=None):
        pairs, share = self._pairs(self.y if y is None else y)
        weight = share if times is None else share * times[self.index]
        w = pairs * weight[:, None] * weight[None]
        wins = (s[:, None] > s[None]) + 0.5 * (s[:, None] == s[None])
        return float((w * wins).sum() / w.sum()) if w.sum() else np.nan

    def bootstrap(self, scores, draws=2000, seed=327):
        """Rows are draws, columns are the given score vectors, people resampled together."""
        rng = np.random.default_rng(seed)
        n = len(self.people)
        out = []
        for _ in range(draws):
            times = np.bincount(rng.integers(0, n, n), minlength=n)
            out.append([self.score(s, times=times) for s in scores])
        return np.array(out)

    def permutation(self, s, draws=2000, seed=327, stratum=None):
        """Shuffle labels among one-class people in a species, and within two-class people."""
        rng = np.random.default_rng(seed)
        units = {}
        for i, w in enumerate(self.who):
            units.setdefault((stratum[i], w), []).append(i)
        single, mixed = {}, []
        for (species, _), rows in units.items():
            if len(set(self.y[rows])) == 1:
                single.setdefault(species, []).append(rows)
            else:
                mixed.append(rows)
        observed, null = self.score(s), []
        for _ in range(draws):
            y = self.y.copy()
            for group in single.values():
                for rows, label in zip(group, rng.permutation([self.y[r[0]] for r in group])):
                    y[rows] = label
            for rows in mixed:
                y[rows] = rng.permutation(self.y[rows])
            null.append(self.score(s, y=y))
        null = np.array(null)
        return (1 + np.sum(null >= observed)) / (1 + np.isfinite(null).sum()), float(np.nanmean(null))


@dataclass
class Rule:
    kind: str
    strength: float
    adjust: bool
    sound: str = "call"

    def _design(self, table, sound):
        x = table.features(self.kind, sound)
        return x, np.isfinite(x).all(1)

    def fit(self, table, rows=None):
        x, good = self._design(table, self.sound)
        weight = balance(table) * good
        if rows is not None:
            weight = weight * rows
        use = weight > 0
        x, w, y, z = x[use], weight[use], table.flying[use], table.nuisance[use]
        self.z_mean, self.z_sd = np.average(z, axis=0, weights=w), z.std(0) + 1e-9
        self.slope = np.zeros((z.shape[1], x.shape[1]))
        if self.adjust:
            zz = (z - self.z_mean) / self.z_sd
            xc = x - np.average(x, axis=0, weights=w)
            self.slope = np.linalg.solve((zz * w[:, None]).T @ zz + np.eye(2), (zz * w[:, None]).T @ xc)
        x = self._clean(x, z)
        self.mean = np.average(x, axis=0, weights=w)
        self.sd = np.sqrt(np.average((x - self.mean) ** 2, axis=0, weights=w)) + 1e-6
        self.model = LogisticRegression(C=self.strength, max_iter=5000)
        self.model.fit(self._scale(x), y, sample_weight=w / w.mean())
        return self

    def _scale(self, x):
        return np.clip((x - self.mean) / self.sd, -5, 5)

    def _clean(self, x, z):
        return x - (z - self.z_mean) / self.z_sd @ self.slope

    def score(self, table, sound=None):
        x, good = self._design(table, sound or self.sound)
        s = np.full(len(x), np.nan)
        s[good] = self.model.decision_function(
            self._scale(self._clean(x[good], table.nuisance[good])))
        return s


class Development:
    """Five folds by person inside the corpus."""

    def __init__(self, table):
        self.table = table
        self.ranking = Ranking(table)
        self.folds = list(GroupKFold(5).split(table.rows, groups=table.column("who")))

    def out_of_fold(self, sound="call", **setting):
        scores = np.zeros(len(self.table.rows))
        for train, test in self.folds:
            rows = np.isin(np.arange(len(scores)), train)
            fitted = Rule(sound=sound, **setting).fit(self.table, rows)
            fold = np.nan_to_num(fitted.score(self.table))
            scores[test] = fold[test]
        return scores

    def search(self, sound="call"):
        results = []
        for kind, strength, adjust in product(FEATURES, STRENGTHS, (False, True)):
            setting = {"kind": kind, "strength": strength, "adjust": adjust}
            results.append(setting | {"score": round(self.ranking.score(
                self.out_of_fold(sound, **setting)), 4)})
        return sorted(results, key=lambda r: -r["score"])


def tables():
    fresh = Table(Sample("fresh").eligible())
    corpus = Table(Sample("corpus").eligible(Sample("fresh").people())).without(fresh.digests)
    return corpus, fresh


def freeze():
    corpus, fresh = tables()
    print("corpus", len(corpus.rows), corpus.lost, "fresh", len(fresh.rows), fresh.lost)
    development = Development(corpus)
    report = {"people_and_recordings_matched": development.ranking.people_used()}
    frozen = {}
    for sound in ("call", "quiet"):
        ranked = development.search(sound)
        best = {k: ranked[0][k] for k in ("kind", "strength", "adjust")}
        report[sound] = {"chosen": ranked[0], "all": ranked}
        frozen[sound] = Rule(sound=sound, **best).fit(corpus)
        for kind in FEATURES if sound == "call" else ():
            first = next(r for r in ranked if r["kind"] == kind)
            frozen[kind] = Rule(kind, first["strength"], first["adjust"]).fit(corpus)
    (OUT / "frozen.pkl").write_bytes(pickle.dumps(frozen))
    report["corpus"] = {"recordings": len(corpus.rows), "lost": corpus.lost}
    report["frozen_sha256"] = hashlib.sha256((OUT / "frozen.pkl").read_bytes()).hexdigest()
    (HERE / "development.json").write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    from rule import freeze as freeze_as_module

    freeze_as_module()
