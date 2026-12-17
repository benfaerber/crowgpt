"""Independent audit of the sealed score. Imports none of the author's modules.

  nice -n 10 pipelines/representation/.venv-birdnet/bin/python \
      experiments/0327-fresh-witnesses/audit.py
"""

import csv
import hashlib
import io
import json
import os
import pickle
import re
import sqlite3
from collections import defaultdict
from pathlib import Path

os.environ.update(CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")

import numpy as np  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA = REPO / "data"
CACHE = DATA / "experiments" / HERE.name
SEED = 20261216


class Recordings:
    """Labelled F and P recordings with their cached measurements, one array per column."""

    CAP = 12

    def __init__(self, name, shut_out=frozenset(), digests=frozenset()):
        with open(HERE / f"labels-{name}.tsv") as src:
            labels = {(r["source"], r["ref"]): r for r in csv.DictReader(src, delimiter="\t")}
        deck = json.loads((CACHE / f"{name}-deck.json").read_text())
        cells = defaultdict(list)
        for card in deck:
            for member in card["members"]:
                label = labels[member["source"], member["ref"]]
                if label["motion"] in ("F", "P") and label["context"] == "-":
                    cells[member["who"], member["slug"], label["motion"]].append(member | label)
        eligible = []
        for cell in sorted(cells):
            eligible += sorted(cells[cell], key=self._draw_order)[:self.CAP]
        self.eligible_people = {r["who"] for r in eligible}
        self.rows, self.items, self.digests, self.lost = [], [], set(), defaultdict(int)
        for row in eligible:
            if row["who"] not in shut_out:
                self._admit(row, digests)
        self._columns()

    @staticmethod
    def _draw_order(row):
        return hashlib.sha256(f"0327-{row['source']}-{row['ref']}".encode()).digest()

    def _admit(self, row, digests):
        path = CACHE / "items" / f"{row['source']}-{row['ref']}.npz"
        with np.load(path) as stored:
            item = {k: stored[k] for k in stored.files}
        if "error" in item:
            self.lost[str(item["error"])] += 1
            return
        digest = str(item["digest"])
        if digest in self.digests or digest in digests:
            self.lost["duplicate"] += 1
            return
        self.digests.add(digest)
        self.rows.append(row)
        self.items.append(item)

    def _columns(self):
        self.who = np.array([r["who"] for r in self.rows])
        self.slug = np.array([r["slug"] for r in self.rows])
        self.party = np.array([r["party"] for r in self.rows])
        self.flying = np.array([r["motion"] == "F" for r in self.rows])
        self.call = np.array([i["embeddings"].mean(0) for i in self.items], float)
        self.quiet = np.array([
            i["quiet_embeddings"].mean(0) if "quiet_embeddings" in i else np.full(1024, np.nan)
            for i in self.items], float)
        self.height = np.array([np.median(i["height"]) for i in self.items])
        self.several = np.array([float(i["several"]) for i in self.items])
        self.cut = np.array([len(i["calls"]) for i in self.items], float)
        self.seconds = np.array([float(i["seconds"]) for i in self.items])
        self.width = np.array([np.median(i["width"]) for i in self.items])
        self.duration = np.array([np.median(np.ptp(i["calls"], axis=1)) for i in self.items])
        self.centroid = np.array([i["measures"][:, 7].mean() for i in self.items], float)

    def catalogue(self):
        db = sqlite3.connect(f"file:{DATA / 'corvid.db'}?mode=ro", uri=True)
        found = []
        for r in self.rows:
            country, recordist, date, lat, lng, raw = db.execute(
                "select country, recordist, date, lat, lng, raw from recordings "
                "where source=? and source_ref=?", (r["source"], r["ref"])).fetchone()
            raw = json.loads(raw or "{}")
            found.append({"country": country or raw.get("cnt"), "recordist": recordist, "date": date,
                          "lat": lat, "lng": lng, "rate": raw.get("smp"), "device": raw.get("dvc"),
                          "method": raw.get("method"), "type": (raw.get("type") or "").lower(),
                          "year": (date or "")[:4]})
        return found


class Classifier:
    """The frozen setting refitted from scratch: species and person balanced logistic regression."""

    def __init__(self, strength=0.01):
        self.strength = strength

    @staticmethod
    def weights(who, slug, flying):
        out = np.zeros(len(who))
        for s in np.unique(slug):
            inside = slug == s
            if len(np.unique(flying[inside])) < 2:
                continue
            for c in (False, True):
                cell = np.flatnonzero(inside & (flying == c))
                names, counts = np.unique(who[cell], return_counts=True)
                per = dict(zip(names, counts))
                for i in cell:
                    out[i] = inside.sum() / 2 / len(names) / per[who[i]]
        return out

    def fit(self, x, who, slug, flying):
        w = self.weights(who, slug, flying) * np.isfinite(x).all(1)
        x, y, w = x[w > 0], flying[w > 0], w[w > 0]
        self.mean = (x * w[:, None]).sum(0) / w.sum()
        self.sd = np.sqrt(((x - self.mean) ** 2 * w[:, None]).sum(0) / w.sum()) + 1e-6
        model = LogisticRegression(C=self.strength, max_iter=5000)
        model.fit(self._scaled(x), y.astype(int), sample_weight=w / w.mean())
        self.coef, self.bias = model.coef_[0], model.intercept_[0]
        return self

    def _scaled(self, x):
        return np.clip((x - self.mean) / self.sd, -5, 5)

    def __call__(self, x):
        return self._scaled(x) @ self.coef + self.bias


class Frozen(pickle.Unpickler):
    """Reads the stored coefficients without loading the author's class."""

    class Shell:
        pass

    def find_class(self, module, name):
        return self.Shell if name == "Rule" else super().find_class(module, name)

    @classmethod
    def classifiers(cls):
        stored = (CACHE / "frozen.pkl").read_bytes()
        digest = hashlib.sha256(stored).hexdigest()
        agreed = json.loads((HERE / "development.json").read_text())["frozen_sha256"] == digest
        out = {}
        for name, shell in cls(io.BytesIO(stored)).load().items():
            rule = Classifier(shell.strength)
            rule.mean, rule.sd = shell.mean, shell.sd
            rule.coef, rule.bias = shell.model.coef_[0], shell.model.intercept_[0]
            out[name] = rule
        return out, agreed


class Contest:
    """Flying against perched, one species and one pair of recordings at a time."""

    def __init__(self, data, caliper=6.0, mask=None, also=None, same_person=None):
        self.data = data
        mask = np.ones(len(data.who), bool) if mask is None else mask
        sizes = defaultdict(int)
        for i in np.flatnonzero(mask):
            sizes[data.who[i], data.slug[i], data.flying[i]] += 1
        pairs = []
        for i in np.flatnonzero(mask & data.flying):
            rivals = np.flatnonzero(mask & ~data.flying & (data.slug == data.slug[i]))
            for j in rivals:
                if caliper is not None and abs(data.height[i] - data.height[j]) > caliper:
                    continue
                if also is not None and not also(i, j):
                    continue
                if same_person is not None and (data.who[i] == data.who[j]) != same_person:
                    continue
                pairs.append((i, j, 1 / sizes[data.who[i], data.slug[i], True]
                              / sizes[data.who[j], data.slug[j], False]))
        self.f, self.p = (np.array([q[k] for q in pairs], int) for k in (0, 1))
        self.w = np.array([q[2] for q in pairs])
        self.people, code = np.unique(data.who, return_inverse=True)
        self.code = code

    def score(self, s, times=None):
        w = self.w if times is None else self.w * times[self.code[self.f]] * times[self.code[self.p]]
        win = np.sign(s[self.f] - s[self.p]) / 2 + 0.5
        return float((w * win).sum() / w.sum()) if w.sum() else np.nan

    def draws(self, *scores, n=2000, seed=SEED):
        rng, size = np.random.default_rng(seed), len(self.people)
        rows = []
        for _ in range(n):
            times = np.bincount(rng.integers(0, size, size), minlength=size)
            rows.append([self.score(s, times) for s in scores])
        return np.array(rows)

    def report(self, s):
        if not len(self.w):
            return None
        boot = self.draws(s)[:, 0]
        who = self.data.who
        return {"score": round(self.score(s), 3), "interval": interval(boot),
                "people": [len(set(who[self.f])), len(set(who[self.p]))]}

    def gap(self, s, rival):
        boot = self.draws(s, rival)
        return {"score": round(self.score(s), 3), "rival": round(self.score(rival), 3),
                "gap": round(self.score(s) - self.score(rival), 3),
                "interval": interval(boot[:, 0] - boot[:, 1]),
                "standard_error": round(float(np.nanstd(boot[:, 0] - boot[:, 1])), 3)}


def interval(values):
    return [round(float(v), 3) for v in np.nanpercentile(values, [2.5, 97.5])]


class Shuffler:
    """Moves the flying label between people, keeping each person's recordings together."""

    def __init__(self, data, seed=SEED):
        self.data, self.rng = data, np.random.default_rng(seed)

    def labels(self):
        d, out = self.data, self.data.flying.copy()
        for s in np.unique(d.slug):
            single = []
            for w in np.unique(d.who[d.slug == s]):
                rows = np.flatnonzero((d.slug == s) & (d.who == w))
                if len(np.unique(d.flying[rows])) == 1:
                    single.append(rows)
                else:
                    out[rows] = self.rng.permutation(d.flying[rows])
            for rows, label in zip(single, self.rng.permutation([d.flying[r[0]] for r in single])):
                out[rows] = label
        return out


class Audit:
    def __init__(self):
        self.fresh = Recordings("fresh")
        self.corpus = Recordings("corpus", self.fresh.eligible_people, self.fresh.digests)
        self.rules, self.hash_agrees = Frozen.classifiers()
        self.s = self.rules["call"](self.fresh.call)
        self.same = self.rules["call"](self.fresh.quiet)
        self.own = self.rules["quiet"](self.fresh.quiet)

    def reproduction(self):
        d = self.fresh
        contest = Contest(d)
        refit = Classifier().fit(self.corpus.call, self.corpus.who, self.corpus.slug, self.corpus.flying)
        has = np.isfinite(self.same)
        paired = Contest(d, mask=has)
        shuffler, observed, null = Shuffler(d), contest.score(self.s), []
        true = d.flying
        for _ in range(1000):
            d.flying = shuffler.labels()
            null.append(Contest(d).score(self.s))
            d.flying = true
        return {
            "frozen_hash_agrees": self.hash_agrees,
            "recordings": [int(d.flying.sum()), int((~d.flying).sum())], "lost": dict(d.lost),
            "training_recordings": len(self.corpus.who),
            "training_people": len(set(self.corpus.who)),
            "primary": contest.report(self.s),
            "permutation_p_1000": round((1 + sum(v >= observed for v in null)) / 1001, 4),
            "refitted_from_scratch": round(contest.score(refit(d.call)), 3),
            "refit_correlation_with_frozen": round(float(np.corrcoef(refit(d.call), self.s)[0, 1]), 4),
            "calls_minus_background_same_rule": paired.gap(self.s, self.same),
            "calls_minus_background_own_rule": paired.gap(self.s, self.own),
            "width_shorter": contest.report(-d.width),
            "onset_to_offset_shorter": contest.report(-d.duration)}

    def placebo_rules(self, n=200):
        """Rules trained on shuffled training labels, scored on the true sealed labels."""
        c, shuffler, contest = self.corpus, Shuffler(self.corpus), Contest(self.fresh)
        scores = []
        for _ in range(n):
            y = shuffler.labels()
            scores.append(contest.score(Classifier().fit(c.call, c.who, c.slug, y)(self.fresh.call)))
        scores = np.array(scores)
        return {"rules": n, "mean": round(float(scores.mean()), 3),
                "central_95": interval(scores),
                "at_least_the_real_score": int((scores >= contest.score(self.s)).sum())}

    def summary_choices(self):
        """Does the score depend on how pairs are weighted or matched?"""
        d = self.fresh
        out = {f"within_{c}_db": Contest(d, c).report(self.s) for c in (1, 2, 3, 6, 10)}
        per = {s: Contest(d, mask=d.slug == s) for s in np.unique(d.slug)}
        usable = {s: c for s, c in per.items() if len(c.w) and min(
            len(set(d.who[c.f])), len(set(d.who[c.p]))) >= 3}
        out["species_equal_weight"] = {
            "species": len(usable),
            "score": round(float(np.mean([c.score(self.s) for c in usable.values()])), 3)}
        out["without_raven"] = Contest(d, mask=d.slug != "common-raven").report(self.s)
        means = {}
        for i, key in enumerate(zip(d.who, d.slug, d.flying)):
            means.setdefault(key, []).append(self.s[i])
        out["different_people_only"] = Contest(d, same_person=False).report(self.s)
        return out

    def rivals(self):
        """Simple properties as scores, then the rule among pairs alike in that property."""
        d = self.fresh
        meta = d.catalogue()
        column = lambda k: np.array([m[k] or "" for m in meta])
        alike = lambda v, width: lambda i, j: abs(v[i] - v[j]) <= width
        equal = lambda v: lambda i, j: v[i] == v[j] and v[i] != ""
        log_length = np.log2(d.seconds)
        year = np.array([float(y or 0) for y in column("year")])
        numeric = {"calls_cut": (d.cut, 1), "recording_length_log2": (log_length, 0.5),
                   "several_callers": (d.several, 0.15), "call_height": (d.height, 2),
                   "call_duration": (np.log2(d.duration), 0.25), "year": (year, 3),
                   "spectral_centre": (d.centroid, 100)}
        out = {}
        for name, (v, width) in numeric.items():
            contest = Contest(d)
            out[name] = {"alone": contest.report(v),
                         "rule_among_alike": Contest(d, also=alike(v, width)).report(self.s)}
        for name in ("country", "rate", "method"):
            out[f"same_{name}"] = {"rule_among_alike": Contest(
                d, also=equal(column(name))).report(self.s)}
        out["party_same"] = {"rule_among_alike": Contest(d, also=equal(d.party)).report(self.s)}
        return out

    def people(self):
        """Leaks between training and test, and how few people carry the score."""
        d, c = self.fresh, self.corpus
        plain = lambda m: tuple(sorted(t for t in re.findall(r"\w+", m["recordist"].casefold()) if len(t) > 1))
        tested = {plain(m) for m in d.catalogue()}
        clean = np.array([plain(m) not in tested for m in c.catalogue()])
        rule = Classifier().fit(c.call[clean], c.who[clean], c.slug[clean], c.flying[clean])
        contest = Contest(d)
        out = sorted(Contest(d, mask=d.who != w).score(self.s) for w in set(d.who))
        load = defaultdict(float)
        for i, j, w in zip(contest.f, contest.p, contest.w):
            load["flying", d.who[i]] += w
            load["perched", d.who[j]] += w
        effective = {}
        for side in ("flying", "perched"):
            v = np.array([w for (c, _), w in load.items() if c == side])
            effective[side] = round(float(v.sum() ** 2 / (v ** 2).sum()), 1)
        return {"training_recordings_by_a_tested_person_under_another_spelling": int((~clean).sum()),
                "score_without_them": round(contest.score(rule(d.call)), 3),
                "leave_one_person_out": [round(out[0], 3), round(out[-1], 3)],
                "effective_people": effective}

    def confounds(self):
        d, meta = self.fresh, self.fresh.catalogue()
        west = np.array([m["country"] in {"United States", "Canada", "Mexico"} for m in meta])
        plain = np.array([set(re.split(r",\s*", m["type"])) <= {"call", "flight call"} for m in meta])
        same = lambda i, j: west[i] == west[j]
        raven = d.slug == "common-raven"
        return {"same_side_of_the_atlantic": Contest(d, also=same).report(self.s),
                "raven_same_side": Contest(d, mask=raven, also=same).report(self.s),
                "only_tagged_call_or_flight_call": Contest(d, mask=plain).report(self.s)}

    def run(self):
        return {"reproduction": self.reproduction(), "placebo_rules": self.placebo_rules(),
                "people": self.people(), "confounds": self.confounds(),
                "summary_choices": self.summary_choices(), "rivals": self.rivals()}


if __name__ == "__main__":
    results = Audit().run()
    (HERE / "audit.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))
