"""A chronological trial ledger. Never import programs or deserialize objects from the study."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "crowgpt" / "src"))
from crowgpt.progress import Run  # isort: skip
import ast
import csv
import hashlib
import io
import itertools
import json
import os
import re
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta

import numpy as np

DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()
SOURCE = DATA / "research" / "outside-finch-call-meaning"
STUDY = SOURCE / "release.zip"
OUT = DATA / "experiments" / HERE.name
CLASSES = ("SO", "DC", "LT", "TE", "TU", "TH", "AG", "DI", "WH", "NE", "BE")
FAMILY = (
    "song",
    "contact",
    "contact",
    "contact",
    "alarm",
    "alarm",
    "conflict",
    "conflict",
    "bond",
    "bond",
    "begging",
)


def archive():
    if (
        hashlib.sha256(STUDY.read_bytes()).hexdigest()
        != "e8da49cc4459d08a726fba3728917b3867dc33a23b3e9576d8db34bab60dd0df"
    ):
        raise ValueError("Check the study release")
    return zipfile.ZipFile(STUDY)


def member(z, name):
    return z.namelist()[0] + name


def table(z, key):
    return list(csv.DictReader(io.StringIO(z.read(key).decode("utf-8-sig"))))


def schedule(z):
    """Only the literal dates and codes from the experimenter's table. No execution."""
    item = json.loads(z.read(member(z, "pythonNotebooks/BEHAV-Figure 2.ipynb")))
    (s,) = [
        x.split("bird_dates = ", 1)[1]
        for c in item["cells"]
        if c["cell_type"] == "code" and "bird_dates = {" in (x := "".join(c["source"]))
    ]

    def iso(m):
        return repr(date(*map(int, m.groups())).isoformat())

    raw = ast.literal_eval(re.sub(r"datetime\.date\(\s*(\d+),\s*(\d+),\s*(\d+)\s*\)", iso, s))
    schedule = {}
    for b, tests in raw.items():
        for key, record in tests.items():
            a, e = record["start"], record["end"]
            a = a if isinstance(a, tuple) else (a,)
            e = e if isinstance(e, tuple) else (e,)
            for x, y in zip(a, e, strict=True):
                start, finish = date.fromisoformat(x), date.fromisoformat(y)
                assert 0 <= (finish - start).days < 30
                for i in range((finish - start).days + 1):
                    d = start + timedelta(days=i)
                    assert (b, d) not in schedule
                    schedule[b, d] = (key.upper(), d.isoformat() == e[-1])
    assert len(raw) == 12 and len(schedule) == 245 and sum(last for c, last in schedule.values()) == 131
    return schedule


def blank(value):
    if value == "nan":
        return -1
    h, m, s = value.split(":")
    return round(1e6 * (int(h) * 3600 + int(m) * 60 + float(s)))


@dataclass(frozen=True)
class Trial:
    time: datetime
    box: str
    stem: str
    sound: str
    caller: str
    interrupt: int
    rt: int
    target: bool
    food: bool


def parse(row):
    time = datetime.fromisoformat(row["time"])
    stem = Path(row["stimulus_name"]).stem
    sound, stim, n, caller, detail = stem.split("_", 4)
    if caller == "Unknown":
        caller += "_" + detail.split("_")[0]
    assert stim == "Stim" and 1 <= int(n) <= 10 and sound.upper() in CLASSES
    assert row["condition_name"] in ("Rewarded", "Unrewarded") and row["max_wait"] == "6.0"
    assert all(row[k] in {"True", "False"} for k in ["correct", "response", "reward"])
    target = row["condition_name"] == "Rewarded"
    y = int(row["response"] == "True")
    rt = blank(row["rt"])
    food = row["reward"] == "True"
    assert (
        (rt != -1) == bool(y)
        and (row["correct"] == "True") == (y != target)
        and food == (target and not y)
    )
    return Trial(
        time,
        Path(row["stimulus_name"]).parents[1].name,
        stem,
        sound.upper(),
        caller,
        y,
        rt,
        target,
        food,
    )


def between(rows):
    return np.array(
        [(b.time - a.time) // timedelta(milliseconds=1) for a, b in itertools.pairwise(rows)], int
    )


def accepted(rows, threshold=500):
    elapsed = between(rows)
    assert (elapsed >= 0).all()
    ids = np.flatnonzero(np.r_[elapsed >= threshold, True])
    dt = between([rows[i] for i in ids])
    possible = np.flatnonzero((dt > 6000) & (dt < 6500))
    remove = []
    for block in np.split(possible, np.flatnonzero(np.diff(possible) != 1) + 1):
        # The study's rule differs on the final sequence of candidate intervals.
        if len(block) >= 4 or (len(block) == 3 and block[-1] == possible[-1]):
            remove.extend(block)
    return np.delete(ids, np.array(remove, int)), len(rows) - len(ids), len(remove)


def source_data(z, cal):
    out = defaultdict(list)
    n = small = 0
    for name in z.namelist():
        s = name[len(z.namelist()[0]) :]
        if not (s.startswith("data/behavior/") and s.count("/") == 4 and s.endswith(".csv")):
            continue
        *_, bird, stamp, filename = s.split("/")
        day = datetime.strptime(stamp, "%d%m%y").date()
        if (bird, day) not in cal:
            continue
        if z.getinfo(name).file_size < 500:
            small += 1
            continue
        rows = list(map(parse, table(z, name)))
        assert filename.startswith(bird) and all(q.time.date() == day for q in rows)
        n += 1
        out[bird, day].extend(rows)
    for x in out.values():
        x.sort(key=lambda t: t.time)
        assert len(x) == len({q.time for q in x})
    return out, n, small


def final(z):
    expected = {}
    for r in table(z, member(z, "data/behavior/resultsBirdR.csv")):
        expected[r["Bird"], r["Call"].upper(), r["Re"] == "Y"] = (int(r["Int"]), int(r["NoInt"]))
    assert len(expected) == 262
    return expected


def extras(z, cal):
    """Track earlier logged examples even when a date was outside the analysis."""
    earliest = {}
    other = Counter()
    times = {}
    for name in z.namelist():
        short = name[len(z.namelist()[0]) :]
        if not (short.startswith("data/behavior/") and short.count("/") == 4 and short.endswith(".csv")):
            continue
        _, _, who, stamp, _ = short.split("/")
        d = datetime.strptime(stamp, "%d%m%y").date()
        if (who, d) in cal and z.getinfo(name).file_size >= 500:
            continue
        for r in table(z, name):
            key = who, Path(r["stimulus_name"]).stem
            earliest[key] = min(earliest.get(key, d), d)
            if "test_categories" in r["stimulus_name"]:
                other[who] += 1
                times[who, d] = True
    return earliest, other, times


def load():
    with archive() as z:
        cal = schedule(z)
        expected = final(z)
        days, n, small = source_data(z, cal)
        earlier, other, times = extras(z, cal)
    actual = {}
    summary = Counter()
    birds = sorted({b for b, d in days})
    trial = []
    calendar = []
    for i, ((b, d), seq) in enumerate(sorted(days.items())):
        label, last = cal[b, d]
        (real,) = {q.sound for q in seq if q.target}
        assert all((q.sound == real) == q.target for q in seq)
        ids, fast, stuck = accepted(seq)
        mismatch = label != real
        keep = set(ids)
        if last:
            assert not mismatch
            for k in [False, True]:
                r = [seq[j] for j in ids if seq[j].target == k]
                t = sum(v.interrupt for v in r)
                actual[b, label, k] = (t, len(r) - t)
        day = (d - date(2016, 1, 1)).days
        calendar.append([birds.index(b), day, label, real, bool(last), len(seq), fast, stuck])
        summary.update(
            {
                "raw": len(seq),
                "accepted": len(ids),
                "close": fast,
                "stuck": stuck,
                "last": len(ids) * last,
                "disputed_trials": len(seq) * mismatch,
                "disputed_days": int(mismatch),
                "wrong_target_flag": sum((q.sound == label) != q.target for q in seq),
            }
        )
        for j, q in enumerate(seq):
            trial.append(
                (
                    birds.index(b),
                    int(b[-1] == "F"),
                    i,
                    day,
                    last,
                    mismatch,
                    CLASSES.index(real),
                    CLASSES.index(q.sound),
                    j,
                    j in keep,
                    earlier.get((b, q.stem), date.max) <= d,
                    (b, d - timedelta(days=1)) in times,
                    q.box,
                    q.caller,
                    q.stem,
                    q.interrupt,
                    q.rt,
                    q.food,
                    round(1e6 * (q.time - datetime.combine(d, datetime.min.time())).total_seconds()),
                )
            )
    diffs = []
    for (b, k, s), exp in expected.items():
        obs = actual.get((b, k, s))
        if obs != exp:
            diffs.append([birds.index(b), k, int(s), list(exp), list(obs) if obs else None])
    headers = [
        "bird",
        "female",
        "session",
        "day",
        "last",
        "disputed",
        "goal",
        "call",
        "index",
        "keep",
        "prior",
        "extra_yesterday",
        "box",
        "voice",
        "stem",
        "peck",
        "rt",
        "food",
        "time",
    ]
    a = {k: np.array(col) for k, col in zip(headers, zip(*trial), strict=True)}
    info = {
        "calendar": calendar,
        "birds": len(birds),
        "dates": len(days),
        "empty_dates": len(cal) - len(days),
        "files": n,
        "tiny": small,
        "extra_trials": sum(other[b] for b in birds),
        "extra_outside_group": sorted(v for k, v in other.items() if k not in birds),
        "earlier_matches": int(a["prior"].sum()),
        "summary": dict(summary),
        "checks": len(expected),
        "diffs": diffs,
    }
    return a, info


def group(*cols):
    if len(cols) == 1:
        return np.unique(cols[0], return_inverse=True)[1].ravel()
    return np.unique(np.stack(cols, axis=1), axis=0, return_inverse=True)[1].ravel()


def first(*cols):
    ids = group(*cols)
    out = np.zeros(len(ids), bool)
    out[np.unique(ids, return_index=True)[1]] = True
    return out


def coverage(*cols, bird):
    ids = group(*cols)
    n = np.bincount(ids[first(ids, bird)])
    return {
        "labels": len(n),
        "shared": int((n >= 2).sum()),
        "shared_trials": int((n[ids] >= 2).sum()),
        "shared_4": int((n >= 4).sum()),
        "max_birds": int(n.max()),
        "presentations": len(ids),
    }


def describe(a):
    from scipy.stats import fisher_exact

    b, g, c = a["bird"], a["goal"], a["call"]
    s, v = group(a["stem"]), group(a["voice"])
    same = g == c
    final = a["last"] & a["keep"]
    good = a["keep"] & ~a["disputed"]
    fisher = Counter()
    for day in np.unique(a["session"][final]):
        x = (a["session"] == day) & final
        counts = np.bincount(2 * (~same[x]) + 1 - a["peck"][x], minlength=4).reshape(2, 2)
        assert counts.sum() == x.sum()
        for side in ("less", "two-sided"):
            p = fisher_exact(counts, alternative=side).pvalue
            goal = CLASSES[g[x][0]]
            fisher[side] += p < 0.05
            if p >= 0.05:
                fisher[side + "_" + goal] += 1
    assert len(np.unique(s)) == len(np.unique(group(c, v, s)))
    design = {}
    for name, base in [("last", final), ("all", good), ("first", good & a["first"])]:
        design[name] = {}
        for k, keep in [("target", base & same), ("foil", base & ~same)]:
            obj = design[name][k] = {
                "voices": len(np.unique(v[keep])),
                "labels": len(np.unique(s[keep])),
                "first_for_bird": int(a["first"][keep].sum()),
            }
            for key, cols in [("stem", (g, s)), ("voice", (g, c, v)), ("type", (g, c))]:
                obj[key] = coverage(*(q[keep] for q in cols), bird=b[keep])
    return {
        "fisher": {k: int(v) for k, v in fisher.items()},
        "design": design,
        "box_coverage": coverage(s, bird=group(a["box"])),
        "boxes": len(np.unique(a["box"])),
        "voices": len(np.unique(v)),
        "unique_stems": len(np.unique(s)),
        "listeners_by_label": coverage(s, bird=b),
    }


def cached():
    with np.load(OUT / "decisions.npz", allow_pickle=False) as f:
        return dict(f)


def main():
    progress = Run("0469 Listening decisions", ["Read trials", "Verify", "Save ledger"])
    with progress.stage("Read trials"):
        a, info = load()
        assert not info["diffs"]
        a["first"] = first(a["bird"], group(a["stem"])) & ~a["prior"]
    with progress.stage("Verify"):
        info.update(describe(a))
    with progress.stage("Save ledger"):
        OUT.mkdir(exist_ok=True, parents=True)
        (OUT / "calendar.json").write_text(json.dumps(info.pop("calendar")) + "\n")
        np.savez_compressed(OUT / "decisions.npz", **a)
        (HERE / "results.json").write_text(json.dumps(info, indent=1, allow_nan=False) + "\n")
    return info
