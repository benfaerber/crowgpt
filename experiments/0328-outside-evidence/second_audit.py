"""An outside attempt to break 0328. Shares no code with the scoring it checks.

  nice -n 10 pipelines/representation/.venv-birdnet/bin/python -I \
      experiments/0328-outside-evidence/second_audit.py
"""

import csv
import json
import os
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import cached_property
from pathlib import Path

os.environ.update(CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "crowgpt" / "src"))

import numpy as np  # noqa: E402
from scipy.optimize import minimize  # noqa: E402
from scipy.special import expit  # noqa: E402

from crowgpt.progress import Run  # noqa: E402

LABELS = REPO / "data/research/outside-rook-identity-context/labels/clean_labels"
CACHE = REPO / "data/experiments" / HERE.name
SEEN_IN_CHOICE = {"Gigi", "Balbo", "Brain", "Pomme", "Elie", "Osiris", "Tom", "Braad"}
VAGUE = {"Inc", "Ignore"}
RIDGE = 0.01


class Sheet:
    """One recording's labels as plain arrays."""

    def __init__(self, path, seconds):
        with open(path, newline="") as handle:
            rows = sorted(csv.DictReader(handle, delimiter="\t"), key=lambda r: (float(r["Start"]), float(r["End"])))
        self.name, self.seconds = path.stem, seconds
        self.start = np.array([float(r["Start"]) for r in rows])
        self.end = np.array([float(r["End"]) for r in rows])
        self.who = np.array([r["Source"] for r in rows])
        self.song = np.array([r["Song"] == "TRUE" for r in rows])
        self.event = [r["Event"] for r in rows]
        self.reached = np.r_[0.0, np.maximum.accumulate(self.end)[:-1]]

    def other_call(self, i, bird):
        return not self.song[i] and self.who[i] != bird and self.who[i] not in VAGUE

    def silences(self):
        begin = np.r_[self.reached, self.end.max()]
        stop = np.r_[self.start, self.seconds]
        return [(b, s) for b, s in zip(begin, stop) if s > b]


class Openings:
    def __init__(self):
        seconds = json.loads((CACHE / "durations.json").read_text())
        self.sheets = [Sheet(p, seconds[p.stem]) for p in sorted(LABELS.glob("*.tsv")) if p.stem in seconds]
        self.where, rows = [], []
        for sheet in self.sheets:
            for i in range(len(sheet.who)):
                quiet = sheet.start[i] - sheet.reached[i]
                if quiet < 5 or sheet.song[i] or sheet.who[i] in VAGUE | {"Pls"}:
                    continue
                last = i + 1 == len(sheet.who)
                if not last and sheet.start[i + 1] < sheet.end[i]:
                    continue
                left = min(5.0, sheet.seconds - sheet.end[i])
                delay = np.inf if last else sheet.start[i + 1] - sheet.end[i]
                replied = delay <= left and sheet.other_call(i + 1, sheet.who[i])
                again = delay <= left and sheet.who[i + 1] == sheet.who[i]
                recent = np.flatnonzero(sheet.end[:i] >= sheet.start[i] - 60)
                mine, song = sheet.who[recent] == sheet.who[i], sheet.song[recent]
                self.where.append((sheet, i))
                rows.append((sheet.who[i], sheet.name, min(delay, left), replied, again, quiet,
                             np.sum(~song & ~mine), np.sum(~song & mine), np.sum(song), sheet.event[i],
                             replied and sheet.who[i + 1] == "Pls"))
        columns = list(zip(*rows))
        self.bird, self.recording = np.array(columns[0]), np.array(columns[1])
        self.wait, self.replied = np.array(columns[2]), np.array(columns[3], bool)
        self.again, self.quiet = np.array(columns[4], bool), np.array(columns[5])
        self.busy = np.array(columns[6:9], float).T
        self.event, self.chorus = list(columns[9]), np.array(columns[10], bool)
        self.group = np.unique([f"{b}/{r}" for b, r in zip(self.bird, self.recording)], return_inverse=True)[1]

    def notes(self):
        tests = [r"^a[pgn]", r"^c[A-Z]", r"nest|n[A-Z]{2}", r"flight|fly", r"begging|bebe|bab", r"unseen"]
        text = [e.replace("(in_Pls)", "").replace("in_Pls", "").strip("_ ") for e in self.event]
        found = np.array([[bool(re.search(t, e)) for t in tests] + [not e or "unmarked" in e] for e in text], float)
        return found


class Sound:
    def __init__(self, openings):
        with np.load(CACHE / "sounds.npz") as saved:
            assert list(saved["keys"]) == [f"{s.name}@{s.start[i]:.6f}" for s, i in openings.where]
            self.saved = {k: saved[k] for k in saved.files}
        self.nuisance = np.column_stack([self.saved["height"], self.saved["floor"],
                                         np.log(np.minimum(openings.quiet, 60)), np.log1p(openings.busy),
                                         openings.notes()])

    def blocks(self, of):
        return [self.saved[f"{of}_shape"].astype(float), self.saved[f"{of}_ear"].astype(float)]


def within(x, group):
    total = np.zeros((group.max() + 1, x.shape[1]))
    np.add.at(total, group, x)
    return x - (total / np.maximum(np.bincount(group), 1)[:, None])[group]


class Contests:
    """Each event against rows of the same bird and recording that had waited at least as long."""

    def __init__(self, group, wait, event, eligible=None):
        self.rows, self.rivals = [], []
        eligible = np.ones(len(group), bool) if eligible is None else eligible
        for i in np.flatnonzero(event & eligible):
            same = np.flatnonzero((group == group[i]) & eligible & (wait >= wait[i]))
            same = same[~(event[same] & (wait[same] == wait[i]))]
            if len(same):
                self.rows.append(i)
                self.rivals.append(same)
        self.rows = np.array(self.rows, int)

    def wins(self, score, rows=None):
        rows = np.arange(len(self.rows)) if rows is None else rows
        return np.array([np.mean((score[self.rows[k]] > score[self.rivals[k]])
                                 + 0.5 * (score[self.rows[k]] == score[self.rivals[k]])) for k in rows])

    def pairs(self, rows):
        a = np.concatenate([np.full(len(self.rivals[k]), self.rows[k]) for k in rows])
        b = np.concatenate([self.rivals[k] for k in rows])
        w = np.concatenate([np.full(len(self.rivals[k]), 1 / len(self.rivals[k]) / len(rows)) for k in rows])
        return a, b, w


class Ranker:
    """Covariates regressed out inside the training birds, then a ridge-penalised pairwise logistic."""

    def __init__(self, blocks, nuisance, group, ridge=RIDGE):
        self.blocks, self.nuisance, self.group, self.ridge = blocks, nuisance, group, ridge

    def _prepare(self, train):
        if self.nuisance is None:
            clean = self.blocks
        else:
            z = (self.nuisance - self.nuisance[train].mean(0)) / (self.nuisance[train].std(0) + 1e-9)
            zc = within(z[train], self.group[train])
            gram = zc.T @ zc + np.eye(z.shape[1])
            clean = [x - z @ np.linalg.solve(gram, zc.T @ within(x[train], self.group[train])) for x in self.blocks]
        return np.hstack([(x - x[train].mean(0)) / (x[train].std(0) + 1e-9) / np.sqrt(x.shape[1]) for x in clean])

    def score(self, train, contests, rows):
        x = self._prepare(train)
        a, b, w = contests.pairs(rows)
        gap = x[a] - x[b]

        def loss(beta):
            m = gap @ beta
            return (w @ np.logaddexp(0, -m) + self.ridge / 2 * beta @ beta,
                    self.ridge * beta - gap.T @ (w * expit(-m)))

        return x @ minimize(loss, np.zeros(x.shape[1]), jac=True, method="L-BFGS-B",
                            options={"maxiter": 2000, "gtol": 1e-7, "ftol": 1e-12}).x


class Bench:
    def __init__(self):
        self.o = Openings()
        self.sound = Sound(self.o)
        self.birds = sorted(set(self.o.bird))
        self.held = [b for b in self.birds if b not in SEEN_IN_CHOICE]

    def ranker(self, of="call", nuisance=True):
        return Ranker(self.sound.blocks(of), self.sound.nuisance if nuisance is True else nuisance, self.o.group)

    def scores(self, ranker, contests, targets, train_contests=None):
        train_contests = train_contests or contests
        out = np.full(len(self.o.bird), np.nan)
        owner = self.o.bird[train_contests.rows]
        for bird in targets:
            rows = np.flatnonzero(owner != bird)
            if len(rows):
                out[self.o.bird == bird] = ranker.score(np.flatnonzero(self.o.bird != bird), train_contests,
                                                        rows)[self.o.bird == bird]
        return out

    def judge(self, score, contests, targets, control=None, draws=2000, seed=1):
        rows = np.flatnonzero(np.isin(self.o.bird[contests.rows], targets))
        wins = contests.wins(score, rows)
        rng = np.random.default_rng(seed)
        out = {"score": float(wins.mean()), "events": len(wins),
               "birds": len(set(self.o.bird[contests.rows[rows]]))}
        spans = [self.boot(wins, unit[contests.rows[rows]], rng, 4000) for unit in (self.o.bird, self.o.recording)]
        low, high = max((np.percentile(s, [2.5, 97.5]) for s in spans), key=np.ptp)
        out |= {"low": float(low), "high": float(high)}
        if draws:
            null = [contests.wins(self.shuffle(score, rng), rows).mean() for _ in range(draws)]
            out["p"] = float((1 + np.sum(np.array(null) >= wins.mean())) / (1 + draws))
            out["null_sd"] = float(np.std(null))
        if control is not None:
            gap = wins - contests.wins(control, rows)
            out["control"] = float((wins - gap).mean())
            out["margin_floor"] = float(min(np.percentile(self.boot(gap, u[contests.rows[rows]], rng, 4000), 5)
                                            for u in (self.o.bird, self.o.recording)))
            out["passed"] = bool(out["score"] >= 0.56 and low > 0.5 and out.get("p", 1) < 0.05
                                 and out["margin_floor"] > 0)
        return out

    @staticmethod
    def boot(values, units, rng, draws):
        index = np.unique(units, return_inverse=True)[1]
        total, count = np.bincount(index, values), np.bincount(index)
        pick = rng.integers(0, len(total), (draws, len(total)))
        return total[pick].sum(1) / count[pick].sum(1)

    @cached_property
    def members(self):
        return [np.flatnonzero(self.o.group == g) for g in range(self.o.group.max() + 1)]

    def shuffle(self, score, rng):
        out = score.copy()
        for m in self.members:
            out[m] = score[rng.permutation(m)]
        return out


class Primary:
    """Check 2: the planned number again, and the same question asked of quick answers only."""

    def __init__(self, bench):
        self.b = bench

    def run(self):
        b, o = self.b, self.b.o
        everything = Contests(o.group, o.wait, o.replied)
        out = {"openings": len(o.bird), "answers": int(o.replied.sum()), "with_rival": len(everything.rows)}
        main = b.scores(b.ranker(), everything, b.held)
        out["as_planned"] = b.judge(main, everything, b.held, b.scores(b.ranker("before"), everything, b.held))
        top = Counter(x for x in o.bird[everything.rows] if x in b.held).most_common(1)[0][0]
        rest = [x for x in b.held if x != top]
        out["without_the_biggest_bird"] = b.judge(main, everything, rest, draws=500)
        for limit in (0.5, 1.0, 2.0):
            quick = Contests(o.group, o.wait, o.replied & (o.wait <= limit))
            for name, targets in (("held", b.held), ("all_birds", b.birds)):
                score = b.scores(b.ranker(), quick, targets)
                control = b.scores(b.ranker("before"), quick, targets)
                out[f"answers_within_{limit}_s_{name}"] = b.judge(score, quick, targets, control)
        late = Contests(o.group, o.wait, o.replied & (o.wait > 1))
        out["placebo_answers_after_1_s_held"] = b.judge(b.scores(b.ranker(), late, b.held), late, b.held)
        return out


class OtherRecipes:
    """Check 2b: does the null hang on the one frozen recipe, or on counting recordings instead of days?"""

    def __init__(self, bench):
        self.b = bench

    def run(self):
        b, o, out = self.b, self.b.o, {}
        day = np.array([r[:8] for r in o.recording])
        for name, keep in (("all_answers", o.wait <= 5), ("within_1_s", o.wait <= 1)):
            contests = Contests(o.group, o.wait, o.replied & keep)
            rows = np.flatnonzero(np.isin(o.bird[contests.rows], b.held))
            grid = {}
            for kind, blocks in (("shape", [0]), ("ear", [1]), ("both", [0, 1])):
                for ridge in (0.001, 0.01, 0.1):
                    ranker = Ranker([b.sound.blocks("call")[k] for k in blocks], b.sound.nuisance, o.group, ridge)
                    wins = contests.wins(b.scores(ranker, contests, b.held), rows)
                    grid[f"{kind} {ridge}"] = float(wins.mean())
                    if (kind, ridge) == ("both", RIDGE):
                        days = day[contests.rows[rows]]
                        spread = b.boot(wins, days, np.random.default_rng(6), 4000)
                        out[f"{name}_by_day"] = [len(set(days)), *np.percentile(spread, [2.5, 97.5]).tolist()]
            out[name] = grid
        return out


class KnownDifferences:
    """Check 4a: can the same machinery rank a real, labelled difference inside one bird and one recording?"""

    def __init__(self, bench):
        self.b = bench

    def run(self):
        b, o = self.b, self.b.o
        text = [e.lower() for e in o.event]
        flat = np.zeros(len(text))
        plain = b.sound.nuisance[:, :6]
        outcomes = {
            "in_flight": np.array([bool(re.search("flight|fly", e)) for e in text]),
            "begging": np.array([bool(re.search("begging|bebe|bab", e)) for e in text]),
            "nest": np.array([bool(re.search("nest", e)) for e in text]),
            "caller_calls_again": None}
        out = {}
        for name, flag in outcomes.items():
            contests = (Contests(o.group, o.wait, o.again) if flag is None else
                        Contests(o.group, np.where(flag, flat, 1.0), flag))
            if len(contests.rows) < 20:
                out[name] = {"events": len(contests.rows)}
                continue
            score = b.scores(b.ranker(nuisance=plain), contests, b.birds)
            control = b.scores(b.ranker("before", plain), contests, b.birds)
            out[name] = b.judge(score, contests, b.birds, control, draws=500)
        return out


class Replies:
    """Check 3: are the extra calls answers, or chance, shared triggers and chorus labels?"""

    def __init__(self, bench):
        self.b = bench

    def moments(self, sheet, i):
        quiet, length = sheet.start[i] - sheet.reached[i], sheet.end[i] - sheet.start[i]
        for begin, stop in sheet.silences():
            at = begin + quiet
            if (stop > at + length and stop != sheet.start[i] and abs(at - sheet.start[i]) <= 600
                    and at + length + 5 <= sheet.seconds):
                yield at + length

    @staticmethod
    def next_call(sheet, time, bird, named_only):
        k = int(np.searchsorted(sheet.start, time))
        if k < len(sheet.who) and sheet.other_call(k, bird) and not (named_only and sheet.who[k] == "Pls"):
            return sheet.start[k] - time
        return np.inf

    def excess(self, named_only, limit=2.0):
        o, rows = self.b.o, defaultdict(list)
        curve = []
        edges = np.array([0, 0.5, 1, 2, 5])
        for n, (sheet, i) in enumerate(o.where):
            if sheet.end[i] + 5 > sheet.seconds:
                continue
            base = [self.next_call(sheet, t, o.bird[n], named_only) for t in self.moments(sheet, i)]
            if base:
                own = o.wait[n] if o.replied[n] and not (named_only and o.chorus[n]) else np.inf
                rows[o.bird[n]].append((own <= limit) - np.mean(np.array(base) <= limit))
                curve.append([np.histogram([own], edges)[0], np.histogram(base, edges)[0] / len(base)])
        means = np.array([np.mean(v) for v in rows.values() if len(v) >= 3])
        rng = np.random.default_rng(2)
        flips = (rng.choice([-1, 1], (20000, len(means))) * means).mean(1)
        after, quiet = np.mean(curve, axis=0)
        return {"points": float(means.mean()),
                "interval": np.percentile(means[rng.integers(0, len(means), (20000, len(means)))].mean(1),
                                          [2.5, 97.5]).tolist(),
                "p": float((1 + np.sum(np.abs(flips) >= abs(means.mean()) - 1e-12)) / 20001),
                "birds": len(means), "edges": edges.tolist(), "after": after.tolist(), "quiet": quiet.tolist()}

    def onset_lags(self):
        """A shared trigger makes second onsets pile up at zero lag from the first onset; an answer does not."""
        lags, lengths, overlapped, chorus_start = [], [], 0, 0
        for sheet in self.b.o.sheets:
            for i in range(len(sheet.who)):
                if sheet.start[i] - sheet.reached[i] < 5 or sheet.song[i]:
                    continue
                if sheet.who[i] == "Pls":
                    chorus_start += 1
                if sheet.who[i] in VAGUE | {"Pls"}:
                    continue
                lengths.append(sheet.end[i] - sheet.start[i])
                if i + 1 < len(sheet.who) and sheet.other_call(i + 1, sheet.who[i]):
                    lag = sheet.start[i + 1] - sheet.start[i]
                    if lag <= 3:
                        lags.append((lag, lengths[-1]))
                        overlapped += lag < lengths[-1]
        lag, length = np.array(lags).T
        edges = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.5, 2.0, 3.0]
        count = np.histogram(lag, edges)[0]
        short, long = length <= np.median(length), length > np.median(length)
        return {"openings": len(lengths), "median_length": float(np.median(lengths)),
                "chorus_openings": chorus_start, "overlapping_named": int(overlapped),
                "onset_lag_edges": edges, "second_onsets_per_second": (count / np.diff(edges)).round(1).tolist(),
                "onset_lag_median_after_short_calls": float(np.median(lag[short & (lag < 2)])),
                "onset_lag_median_after_long_calls": float(np.median(lag[long & (lag < 2)])),
                "gap_median_after_short_calls": float(np.median((lag - length)[short & (lag < 2)])),
                "gap_median_after_long_calls": float(np.median((lag - length)[long & (lag < 2)]))}

    def run(self):
        both, named = self.excess(False), self.excess(True)
        after, quiet = np.array(both["after"]), np.array(both["quiet"])
        return {"any_other_bird": both, "named_both_sides": named,
                "share_of_answers_beyond_chance": {
                    "by_delay": np.clip(1 - quiet / after, 0, 1).round(2).tolist(),
                    "within_5_s": float(np.clip(1 - quiet / after, 0, 1) @ after / after.sum())},
                "onsets": self.onset_lags()}


class Busy:
    """Check 5: does recent calling predict answers, or just more calls of any kind?"""

    def __init__(self, bench):
        self.b = bench

    def run(self):
        b, o = self.b, self.b.o
        nuisance, out = b.sound.nuisance, {}
        everything = Contests(o.group, o.wait, o.replied)
        for name, columns in (("all_covariates", range(13)), ("loudness_and_background", [0, 1]),
                              ("before_the_call_only", range(2, 6)), ("notes", range(6, 13))):
            ranker = Ranker([nuisance[:, list(columns)]], None, o.group)
            out[name] = b.judge(b.scores(ranker, everything, b.held), everything, b.held, draws=1000)
        others = nuisance[:, 3]
        for name, keep in (("others_last_minute_quick_0.5_s", o.wait <= 0.5),
                           ("others_last_minute_after_1_s", o.wait > 1), ("others_last_minute_all", o.wait <= 5)):
            contests = Contests(o.group, o.wait, o.replied & keep)
            out[name] = b.judge(others, contests, b.birds, draws=1000)
        out["others_last_minute_before_quiet_moments"] = self.quiet_moments()
        return out

    def quiet_moments(self):
        """Same predictor at moments when nobody opened: five quiet seconds, then does anyone call within 5 s?"""
        wins, units = [], []
        for sheet in self.b.o.sheets:
            busy, called = [], []
            for begin, stop in sheet.silences():
                at = begin + 5
                if stop > at and at + 5 <= sheet.seconds:
                    recent = (sheet.end >= at - 60) & (sheet.start < at) & ~sheet.song
                    busy.append(recent.sum())
                    k = int(np.searchsorted(sheet.start, at))
                    called.append(k < len(sheet.who) and sheet.start[k] <= at + 5 and not sheet.song[k])
            busy, called = np.array(busy), np.array(called, bool)
            if called.any() and (~called).any():
                for x in busy[called]:
                    wins.append(np.mean((x > busy[~called]) + 0.5 * (x == busy[~called])))
                    units.append(sheet.name)
        rng = np.random.default_rng(3)
        boot = Bench.boot(np.array(wins), np.array(units), rng, 4000)
        return {"score": float(np.mean(wins)), "low": float(np.percentile(boot, 2.5)),
                "high": float(np.percentile(boot, 97.5)), "events": len(wins), "recordings": len(set(units))}


class Endings:
    """Check 6: is the long last gap special to the end, or do all gaps grow?"""

    def __init__(self, bench):
        self.b = bench

    def run(self):
        last, middle = defaultdict(list), defaultdict(list)
        for sheet in self.b.o.sheets:
            run = []
            for i in range(len(sheet.who) + 1):
                joins = (run and i < len(sheet.who) and sheet.who[i] == sheet.who[run[-1]] and not sheet.song[i]
                         and sheet.start[i] - sheet.end[run[-1]] <= 1)
                if joins:
                    run.append(i)
                    continue
                if len(run) >= 4:
                    gaps = np.diff(sheet.start[run])
                    bird = sheet.who[run[0]]
                    steps = np.sign(np.diff(gaps)) / 2 + 0.5
                    last[bird].append(steps[-1])
                    middle[bird] += list(steps[:-1])
                clean = (i < len(sheet.who) and sheet.who[i] not in VAGUE | {"Pls"} and not sheet.song[i]
                         and sheet.start[i] >= sheet.reached[i])
                run = [i] if clean else []
        birds = [b for b in last if len(last[b]) >= 3]
        gap = np.array([np.mean(last[b]) - np.mean(middle[b]) for b in birds])
        rng = np.random.default_rng(4)
        boot = gap[rng.integers(0, len(gap), (20000, len(gap)))].mean(1)
        return {"last_over_previous": float(np.mean([np.mean(last[b]) for b in birds])),
                "earlier_steps": float(np.mean([np.mean(middle[b]) for b in birds])),
                "difference": float(gap.mean()), "interval": np.percentile(boot, [2.5, 97.5]).tolist(),
                "birds": len(birds), "sequences": int(sum(len(last[b]) for b in birds))}


class Planting:
    """Check 4b: the bar's power when only the answers beyond chance depend on the sound."""

    PROPERTIES = {"length": 0, "brightness": 2, "harmonicity": 7, "roughness": 10}

    def __init__(self, bench, genuine):
        self.b, self.genuine = bench, genuine
        o = bench.o
        z, x = within(bench.sound.nuisance, o.group), within(bench.sound.saved["call_shape"].astype(float), o.group)
        x = x - z @ np.linalg.lstsq(z, x, rcond=None)[0]
        self.x = x / x.std(0)
        self.bins = np.searchsorted([0.5, 1, 2], o.wait, side="left")

    def deal(self, column, strength, rng, diluted, personal):
        o = self.b.o
        pull = strength * self.x[:, column]
        if personal:
            signs = dict(zip(self.b.birds, rng.choice([-1, 1], len(self.b.birds))))
            pull = pull * np.array([signs[b] for b in o.bird])
        replied, wait, driven = o.replied.copy(), o.wait.copy(), []
        for group in self.b.members:
            for i in group[o.replied[group]][np.argsort(o.wait[group][o.replied[group]])]:
                at = group[replied[group] & (wait[group] == o.wait[i])]
                if not len(at):
                    continue
                i = at[0]
                risk = group[(wait[group] > wait[i]) | (group == i)]
                real = not diluted or rng.random() < self.genuine[self.bins[i]]
                weight = np.exp(pull[risk] - pull[risk].max()) if real else np.ones(len(risk))
                j = rng.choice(risk, p=weight / weight.sum())
                replied[[i, j]], wait[[i, j]] = replied[[j, i]], wait[[j, i]]
                driven += [j] if real else []
        return replied, wait, pull, np.array(driven, int)

    def once(self, job):
        strength, diluted, personal, seed = job
        rng = np.random.default_rng([77, int(strength * 100), diluted, personal, seed])
        column = list(self.PROPERTIES.values())[seed % 4]
        replied, wait, pull, driven = self.deal(column, strength, rng, diluted, personal)
        contests, b = Contests(self.b.o.group, wait, replied), self.b
        score = b.scores(b.ranker(), contests, b.held)
        control = b.scores(b.ranker("before"), contests, b.held)
        found = b.judge(score, contests, b.held, control, draws=200, seed=seed)
        rows = np.flatnonzero(np.isin(b.o.bird[contests.rows], b.held))
        moved = rows[np.isin(contests.rows[rows], driven)]
        return job, float(contests.wins(pull, rows).mean()), float(contests.wins(pull, moved).mean()), found


_planting = None


def start(genuine):
    global _planting
    _planting = Planting(Bench(), genuine)


def plant(job):
    return _planting.once(job)


def power(genuine, repeats=100):
    jobs = [(s, d, p, r) for r in range(repeats)
            for s, d, p in ((0.45, False, False), (0.6, False, False), (0.6, True, False), (0.9, True, False),
                            (1.2, True, False), (1.5, True, False), (0.9, False, True))]
    run, found = Run("0328 second audit planted answers", ["planted"]), []
    with run.stage("planted") as stage, ProcessPoolExecutor(3, initializer=start, initargs=(genuine,)) as pool:
        for result in pool.map(plant, jobs):
            found.append(result)
            stage.update(len(found), len(jobs))
    out = []
    for key in dict.fromkeys(j[:3] for j in jobs):
        part = [f for f in found if f[0][:3] == key]
        out.append({"strength": key[0], "only_answers_beyond_chance": key[1], "different_for_each_bird": key[2],
                    "true_score_all_answers": float(np.mean([f[1] for f in part])),
                    "true_score_of_driven_answers": float(np.mean([f[2] for f in part])),
                    "found_score": float(np.mean([f[3]["score"] for f in part])),
                    "passed": float(np.mean([f[3]["passed"] for f in part])), "repeats": len(part)})
    return out


def main():
    path = HERE / "second_audit.json"
    report = json.loads(path.read_text()) if path.exists() else {}
    bench = Bench()
    for name, check in (("replies", Replies), ("primary", Primary), ("other_recipes", OtherRecipes),
                        ("known_differences", KnownDifferences), ("busy", Busy), ("endings", Endings)):
        if name not in report:
            report[name] = check(bench).run()
            path.write_text(json.dumps(report, indent=1))
            print(name, json.dumps(report[name], indent=1), flush=True)
    if "power" not in report:
        report["power"] = power(report["replies"]["share_of_answers_beyond_chance"]["by_delay"])
        path.write_text(json.dumps(report, indent=1))
        print(json.dumps(report["power"], indent=1))


if __name__ == "__main__":
    main()
