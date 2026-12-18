import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / "0498-the-first-recording"),
    str(HERE.parent / "0478-what-the-decoder-can-see"),
]
import acoustic_key as ak  # isort: skip
import shortcuts as sc  # isort: skip
import hashlib
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from itertools import combinations

import numpy as np

ll = ak.rl.ll
Run = ll.Run
OUT = ll.DATA / "experiments" / HERE.name
PREV = HERE.parent / "0499-same-sounds-different-history"


def library():
    path = ak.SOURCE / "young.zip"
    if hashlib.md5(path.read_bytes()).hexdigest() != "896d8b1a691c4ae7bd7bcdcf3880bf00":
        raise ValueError("Check juvenile archive")
    bank = defaultdict(lambda: defaultdict(list))
    with ak.archive() as adult, zipfile.ZipFile(path) as young:
        for group in (adult, young):
            for k, s in ak.index(group).items():
                for j, v in s.items():
                    bank[k][j].extend(v)
    return bank


@dataclass(frozen=True)
class Key:
    pair: tuple
    start: str
    components: tuple
    complete: bool
    issue: str


def decode(name, bank):
    """Use the first pair of digits as a proposed index, with no spelling correction."""
    fields = name.split("_", 4)
    if len(fields) < 5:
        return Key((), "", (), False, "no_label")
    kind, stim, _idx, voice, text = fields
    kind = kind.upper()
    if voice == "Unknown":
        suffix, text = text.split("_", 1)
        voice += "_" + suffix
    pair = (kind, voice)
    if stim != "Stim" or kind not in ll.CLASSES:
        raise ValueError("Unknown task")
    size = 6 if kind in {"BE", "SO"} else 12
    book = bank.get(pair, {})

    def lookup(s):
        if len(s) != 2 or not s.isdecimal():
            return ""
        v = book.get(int(s), ())
        return v[0] if len(v) == 1 else ""

    head = lookup(text[:2])
    tokenized = len(text) == size and text.isdecimal()
    tokens = tuple(lookup(text[i : i + 2]) for i in range(0, len(text), 2)) if tokenized else ()
    valid = tokenized and all(tokens)
    if valid:
        assert head == tokens[0]
    reason = "complete" if valid else ("nonstandard" if not tokenized else "unresolved")
    return Key(pair, head, tuple(t for t in tokens if t), valid, reason)


def inventory(names, key, spectra):
    counts = Counter()
    starts = set()
    tokens = set()
    for n in names:
        k = key[n]
        counts["files"] += 1
        counts[k.issue] += 1
        counts["opening"] += bool(k.start)
        counts["reference"] += n in spectra
        if k.start:
            starts.add(k.start)
        if k.complete:
            tokens.update(k.components)
    return {**dict(counts), "different_first": len(starts), "different_any_complete": len(tokens)}


@dataclass(frozen=True)
class Trial:
    e: object
    active: bool
    food: bool
    slot: str


def raw():
    with ll.archive() as z:
        cal = ll.schedule(z)
        birds = sorted({b for b, d in cal})
        out = defaultdict(list)
        for item in z.namelist():
            f = Path(item)
            if f.suffix != ".csv" or len(f.parts) != 6 or f.parts[1:3] != ("data", "behavior"):
                continue
            b = f.parts[3]
            if b not in birds:
                continue
            assert f.name.startswith(b)
            d = datetime.strptime(f.parts[4], "%d%m%y").date()
            eligible = (b, d) in cal and z.getinfo(item).file_size >= 500
            for row in ll.table(z, item):
                assert datetime.fromisoformat(row["time"]).date() == d
                stem = Path(row["stimulus_name"]).stem
                if len(stem.split("_")) >= 5:
                    record = sc.parse(row)
                else:
                    assert not eligible
                    time = round(
                        (datetime.fromisoformat(row["time"]) - datetime(2016, 1, 1)).total_seconds()
                        * 1e6
                    )
                    record = sc.Event(
                        time,
                        -1,
                        stem,
                        row["condition_name"] == "Rewarded",
                        row["response"] == "False",
                        0.0,
                    )
                slot = Path(row["stimulus_name"]).parts[-3]
                out[birds.index(b), d].append(Trial(record, eligible, row["reward"] == "True", slot))
    for data in out.values():
        data.sort(key=lambda x: x.e.time)
    return {(birds.index(b), d): (ll.CLASSES.index(c), last) for (b, d), (c, last) in cal.items()}, out


@dataclass
class Experience:
    names: set = field(default_factory=set)
    pairs: set = field(default_factory=set)
    voices: set = field(default_factory=set)
    starts: set = field(default_factory=set)
    items: set = field(default_factory=set)
    uncertain: set = field(default_factory=set)
    missing: bool = False
    short_types: set = field(default_factory=set)

    def add(self, name, k):
        self.names.add(name)
        if not k.pair:
            self.missing = True
            c = name.split("-")[-2] if "-" in name else name.split("_")[0]
            # Include the early NC label as a possible nest example for a sensitivity check.
            c = "NE" if c == "NC" else c.upper()
            if c not in ll.CLASSES:
                raise ValueError("Unrecognized short type")
            self.short_types.add(c)
            return
        self.pairs.add(k.pair)
        self.voices.add(k.pair[1])
        if k.start:
            self.starts.add(k.start)
            self.items.add(k.start)
        self.items.update(k.components)
        if not k.complete:
            self.uncertain.add(k.pair)

    def features(self, name, k):
        clear = k.pair not in self.uncertain
        return (
            name in self.names,
            k.pair in self.pairs,
            k.pair[1] in self.voices,
            k.start in self.starts,
            k.start in self.items,
            not self.items.isdisjoint(k.components),
            not clear,
            self.missing,
            k.pair[0] in self.short_types,
        )


FEATURES = (
    "file",
    "pair",
    "voice",
    "first",
    "first_anywhere",
    "shared",
    "uncertain",
    "short",
    "short_type",
)
HISTORY = ("prior", "eligible", "earned", "ever")


def rebuild(a, cal, out, keys):
    # Independent traversal of raw records. Use cached labels only to verify correspondence.
    ever = defaultdict(Experience)
    for (bird, day), trials in out.items():
        for t in trials:
            if t.e.target:
                ever[bird].add(t.e.stem, keys[t.e.stem])
    n = len(a["bird"])
    mask = np.zeros((n, len(HISTORY), len(FEATURES)), bool)
    p = np.zeros(n, bool)
    complete = np.zeros(n, bool)
    opening = np.full(n, -1, int)
    tokens = sorted({k.start for k in keys.values() if k.start})
    codes = {name: i for i, name in enumerate(tokens)}
    tests = {}
    sched = {}
    histories = defaultdict(lambda: (Experience(), Experience(), Experience()))
    k = 0
    for (bird, d), seq in sorted(out.items()):
        prior, eligible, earned = histories[bird]
        extra = {tr.e.stem for tr in seq if not tr.active}
        rows = [tr.e for tr in seq if tr.active]
        if rows:
            approved = set(sc.clean(rows))
            assert len(rows) == len(set(rows))
            (target,) = {t.label for t in rows if t.target}
            assert all((t.label == target) == t.target for t in rows)
            actual = (bird, d)
            sched[actual] = (target, cal[actual][0] == target)
            tests[actual] = {}
        idx = 0
        for tr in seq:
            t = tr.e
            key = keys[t.stem]
            if tr.active:
                assert key.pair == (ll.CLASSES[t.label], a["voice"][k])
                assert (
                    bird,
                    (d - date(2016, 1, 1)).days,
                    idx,
                    t.stem,
                    target,
                    t.label,
                    t.wait,
                    t in approved,
                ) == (
                    a["bird"][k],
                    a["day"][k],
                    a["index"][k],
                    a["stem"][k],
                    a["goal"][k],
                    a["call"][k],
                    1 - a["peck"][k],
                    a["keep"][k],
                )
                assert (
                    t.time == int(a["day"][k]) * 86400_000000 + int(a["time"][k])
                    and tr.slot == a["box"][k]
                )
                assert (t.stem not in prior.names and t.stem not in extra) == a["first"][k]
                mask[k] = [h.features(t.stem, key) for h in (prior, eligible, earned, ever[bird])]
                p[k] = bool(key.start)
                opening[k] = codes.get(key.start, -1)
                complete[k] = key.complete
                if t in approved and not t.target and t.stem not in prior.names and t.stem not in extra:
                    tests[actual][t.stem] = (t.wait, k)
                k += 1
                idx += 1
            prior.add(t.stem, key)
            if t.target:
                eligible.add(t.stem, key)
            if tr.food:
                earned.add(t.stem, key)
    assert k == n and np.array_equal(p, opening >= 0)
    switches = []
    for (bird, d), (today, ok) in sorted(sched.items()):
        old, clear = sched.get((bird, d - timedelta(days=1)), (-1, False))
        if ok and clear and old != today:
            switches.append((bird, d, today, old))
    flags = {
        name + "_" + feature: mask[:, j, i]
        for j, name in enumerate(HISTORY)
        for i, feature in enumerate(FEATURES)
    }
    flags.update(complete=complete, opening=opening)
    return switches, tests, flags


def revisit(switches, tests, keys, spectra):
    reference = json.loads((PREV / "results.json").read_text())
    expected = {(tuple(r["ids"]), r["target"]): r for r in reference["comparisons"]}
    result = {}
    all_names = []
    trials = []
    counts = Counter()
    for (u, d, c, prior), (v, e, goal, old) in combinations(switches, 2):
        if c != goal or u == v or prior == old:
            continue
        left, right = tests[u, d], tests[v, e]
        common = left.keys() & right.keys()
        two = [[f for f in sorted(common) if keys[f].pair[0] == ll.CLASSES[tag]] for tag in (prior, old)]
        if not all(two):
            continue
        pair = (u + 1, v + 1), ll.CLASSES[c]
        row = expected[pair]
        counts["pairs"] += 1
        scores = []
        for j, (files, side) in enumerate(zip(two, ("old_left", "old_right"), strict=True)):
            ref = row[side]
            a, b = [[tab[f][0] for f in files] for tab in [left, right]]
            assert [len(files), sum(a), sum(b)] == [ref["n"], ref["left_waits"], ref["right_waits"]]
            high = sum(i > k for i, k in zip(a, b, strict=True))
            low = sum(i < k for i, k in zip(a, b, strict=True))
            assert [high, low] == [ref["left_higher"], ref["right_higher"]]
            counts["direction"] += high if not j else low
            counts["opposite"] += low if not j else high
            scores.append((sum(a) - sum(b)) / len(files))
            all_names.extend(files)
            trials.extend(tab[f][1] for f in files for tab in (left, right))
        score = (scores[0] - scores[1]) / 2
        assert np.isclose(score, row["delta"])
        result[pair] = score
    assert set(result) == set(expected) and counts["pairs"] == len(expected) == 15
    return {
        **dict(counts),
        "switches": len(switches),
        "trial_uses": len(trials),
        "different_trials": len(set(trials)),
        "positive": sum(d > 0 for d in result.values()),
        "mean": float(np.mean(list(result.values()))),
        "all_matched": inventory(all_names, keys, spectra),
        "distinct": inventory(set(all_names), keys, spectra),
    }


def load():
    with np.load(OUT / "flags.npz", allow_pickle=False) as z:
        return dict(z)


def main():
    job = Run("0500 Stimulus material", ["library", "starts", "verify", "pairs"])
    with job.stage("library"):
        bank = library()
        a = ll.cached()
        with np.load(ak.OUT / "spectra.npz", allow_pickle=False) as z:
            spectra = set(z["name"].tolist())
    with job.stage("starts"):
        cal, out = raw()
        keys = {s: decode(s, bank) for s in sorted({t.e.stem for group in out.values() for t in group})}
        classes = {
            c: inventory(set(a["stem"][a["call"] == j]), keys, spectra) for j, c in enumerate(ll.CLASSES)
        }
        report = {
            "classes": classes,
            "total": inventory(set(a["stem"]), keys, spectra),
            "starts": sum(map(len, out.values())),
            "untraceable": sum(not keys[t.e.stem].pair for group in out.values() for t in group),
        }
    with job.stage("verify"):
        switches, tests, flags = rebuild(a, cal, out, keys)
        OUT.mkdir(exist_ok=True, parents=True)
        np.savez_compressed(OUT / "flags.npz", **flags)
        report["verified"] = len(a["stem"])
    with job.stage("pairs"):
        report["pairs"] = revisit(switches, tests, keys, spectra)
        (HERE / "results.json").write_text(json.dumps(report, indent=1, allow_nan=False) + "\n")
    return report
