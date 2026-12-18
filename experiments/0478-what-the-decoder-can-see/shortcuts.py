import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0469-decisions-on-the-last-day"))
import listening_log as ll  # isort: skip

import csv
import io
import json
from collections import defaultdict, namedtuple
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from itertools import groupby
from math import factorial

import numpy as np
from numba import njit

Prev = HERE.parent / "0477-the-erased-calendar"

Event = namedtuple("Event", "time label stem target wait latency")


def parse(row):
    t = datetime.fromisoformat(row["time"])
    stamp = round((t - datetime(2016, 1, 1)).total_seconds() * 1e6)
    stem = Path(row["stimulus_name"]).stem
    tag = ll.CLASSES.index(stem.split("_")[0].upper())
    target = row["condition_name"] == "Rewarded"
    wait = int((row["correct"] == "True") == target)
    assert wait == int(row["response"] == "False")
    latency = 0.0
    if not wait:
        h, m, s = row["rt"].split(":")
        latency = 3600 * int(h) + 60 * int(m) + float(s)
    return Event(stamp, tag, stem, target, wait, latency)


def clean(seq):
    # Reimplement published filter by grouping runs of equal interval status.
    fast_free = [v for i, v in enumerate(seq) if i == len(seq) - 1 or seq[i + 1].time >= v.time + 500000]
    runs = []

    def risky(i):
        dt = fast_free[i + 1].time - fast_free[i].time
        return 6001000 <= dt < 6500000

    for match, group in groupby(range(len(fast_free) - 1), key=risky):
        if match:
            runs.append(list(group))
    bad = set()
    for j, run in enumerate(runs):
        if len(run) > 3 or (j + 1 == len(runs) and len(run) == 3):
            bad.update(run)
    return [v for i, v in enumerate(fast_free) if i not in bad]


def read():
    with ll.archive() as z:
        cal = ll.schedule(z)
        subjects = sorted({b for b, d in cal})
        scheduled = {(b, d): ll.CLASSES.index(k) for (b, d), (k, last) in cal.items() if last}
        days = defaultdict(list)
        exposure = defaultdict(set)
        pay = defaultdict(set)
        for name in z.namelist():
            f = Path(name)
            if f.suffix != ".csv" or len(f.parts) != 6 or f.parts[1:3] != ("data", "behavior"):
                continue
            who = f.parts[3]
            day = datetime.strptime(f.parts[4], "%d%m%y").date()
            for row in csv.DictReader(io.StringIO(z.read(name).decode("utf-8-sig"))):
                path = Path(row["stimulus_name"])
                exposure[who, path.stem].add(day)
                if row["condition_name"] == "Rewarded":
                    pay[who].add(path.stem)
                if z.getinfo(name).file_size < 500 or "test_categories" not in str(path):
                    continue
                if who in subjects and (who, day) not in scheduled:
                    continue
                days[who, day].append(parse(row))
    sets = defaultdict(dict)
    for (who, day), seq in days.items():
        (goal,) = {e.label for e in seq if e.target}
        assert all((e.label == goal) == e.target for e in seq)
        if who in subjects:
            assert goal == scheduled[who, day]
        if goal not in sets[who] or day > sets[who][goal][0]:
            sets[who][goal] = day, sorted(seq)
    assert len(sets) == 14
    return subjects, sets, pay, exposure


def prepare(who, items, pay, exposure):
    keys = sorted(items)
    n = len(keys)
    modes = ("original", "starts", "equal", "never_paid", "one_day", "bit", "counts", "time")
    out = {tag: np.full((n, n), np.nan) for tag in modes}
    obs = {}
    for j, goal in enumerate(keys):
        _, s = items[goal]
        good = clean(s)
        for h, q in enumerate(keys):
            if h == j:
                continue
            events = [e for e in good if e.label == q]
            obs[j, h] = events
            unique = {e.stem: e for e in reversed(events) if len(exposure[who, e.stem]) == 1}
            latency = [e.latency for e in events if not e.wait]
            for group, r in [
                ("original", events),
                ("starts", [e for e in s if e.label == q]),
                ("never_paid", [e for e in events if e.stem not in pay[who]]),
                ("one_day", unique.values()),
            ]:
                if r:
                    out[group][j, h] = np.mean([e.wait for e in r])
            if latency:
                out["time"][j, h] = np.median(latency)
            out["counts"][j, h] = len(events)
    common = min(len(r) for r in obs.values())
    if common:
        for (j, h), r in obs.items():
            out["equal"][j, h] = np.mean([e.wait for e in r[:common]])
    q = out["original"]
    means = np.nansum(q, 1) / np.maximum(1, np.isfinite(q).sum(1))
    out["bit"] = np.where(np.isfinite(q), (q > means[:, None]).astype(float), np.nan)
    order = np.argsort([items[k][0] for k in keys])
    return np.array(keys), order, out, common


def residual(m):
    x = m.copy()
    np.fill_diagonal(x, np.nan)
    avg = np.nansum(x, 1) / np.maximum(1, np.isfinite(x).sum(1))
    return np.nan_to_num(x - avg[:, None])


@njit(nogil=True, cache=True)
def walk(x):
    """Depth-first visits. At each node remember the bonus to every unused type."""
    n = len(x)
    path = np.zeros(n, np.int64)
    best = np.zeros(n, np.int64)
    bonus = np.zeros((n, n))
    remain = np.zeros(n, np.int64)
    options = np.zeros(n, np.int64)
    value = np.zeros(n)
    remain[0] = options[0] = (1 << n) - 1
    lookup = np.zeros(1 << n, np.int64)
    for i in range(n):
        lookup[1 << i] = i
    depth = 0
    top = -1.0e300
    ties = count = 0
    while depth >= 0:
        if not options[depth]:
            depth -= 1
            continue
        bit = options[depth] & -options[depth]
        options[depth] ^= bit
        pos = lookup[bit]
        path[depth] = pos
        new = value[depth] + bonus[depth, pos]
        if depth == n - 1:
            count += 1
            if new > top + 1.0e-12:
                top = new
                best = path.copy()
                ties = 1
            elif abs(new - top) < 1.0e-12:
                ties += 1
        else:
            mask = remain[depth] ^ bit
            remain[depth + 1] = options[depth + 1] = mask
            while mask:
                shift = mask & -mask
                k = lookup[shift]
                bonus[depth + 1, k] = x[k, pos] + 0.5 * bonus[depth, k]
                mask ^= shift
            depth += 1
            value[depth] = new
    return best, top, ties, count


def measure(x, order, shuffle):
    r = residual(x)
    decoded, best, ties, count = walk(np.ascontiguousarray(r[np.ix_(shuffle, shuffle)]))
    assert count == factorial(len(x))
    path = np.argsort(order)[shuffle[decoded]]
    return {
        "n": len(x),
        "score": float(best),
        "ties": ties,
        "sequence": (path + 1).tolist(),
        "links": int((np.diff(path) == 1).sum()),
        "pairs": int(np.triu(path[:, None] < path[None, :], 1).sum()),
        "missing": int(np.isnan(x).sum() - len(x)),
    }


def checks(sub, sets, pay, exposure):
    rng = np.random.default_rng(478)
    ref = json.loads((Prev / "results.json").read_text())["primary"]["by_listener"]
    targets = np.full((len(sub), 11, 11), np.nan)
    for i, q in enumerate(sub):
        keys, _, modes, _ = prepare(q, sets[q], pay, exposure)
        targets[i][np.ix_(keys, keys)] = modes["original"]
    # Independent equality check without importing the first optimizer.
    a = ll.cached()
    ok = a["keep"] & a["last"] & (a["goal"] != a["call"])
    # Discard the column with no corresponding task for the 10-type listener.
    present = np.isfinite(targets).any(axis=2)
    rows = np.flatnonzero(ok & present[a["bird"], a["call"]])
    cells = defaultdict(list)
    for i in rows:
        cells[a["bird"][i], a["goal"][i], a["call"][i]].append(1 - a["peck"][i])
    assert len(cells) == np.isfinite(targets).sum()
    assert all(np.mean(r) == targets[k] for k, r in cells.items())
    jobs = {}
    ns = []
    for i, q in enumerate(sub):
        keys, order, modes, common = prepare(q, sets[q], pay, exposure)
        ns.append(common)
        peer = np.delete(targets, i, axis=0)
        mean = np.nansum(peer, 0) / np.maximum(1, np.isfinite(peer).sum(0))
        np.fill_diagonal(mean, np.nan)
        modes["others"] = mean[np.ix_(keys, keys)]
        shuffle = rng.permutation(len(keys))
        for label, t in modes.items():
            jobs[label, i] = (t, order, shuffle)
    return jobs, ns, len(cells), ref


def outside(sub, sets, pay, exposure):
    rng = np.random.default_rng(479)
    r = {}
    for q, v in sorted(sets.items()):
        if q in sub:
            continue
        if len(v) == 11:
            cutoff = v[ll.CLASSES.index("LT")][0]
            partial = {k: d for k, d in v.items() if d[0] < cutoff}
            assert len(partial) == 6
            tests = [("prior", partial), ("full", v)]
        else:
            assert len(v) == 3
            tests = [("partial", v)]
        for tag, m in tests:
            keys, order, modes, _ = prepare(q, m, pay, exposure)
            r[tag] = measure(modes["original"], order, rng.permutation(len(keys)))
    return r


def main():
    stages = ["Read raw starts", "Rebuild", "Search", "Outside"]
    run = ll.Run("0478 Checks on hidden dates", stages)
    with run.stage(stages[0]):
        args = read()
        walk(np.eye(4))
    with run.stage(stages[1]):
        jobs, ns, n, ref = checks(*args)
    with run.stage(stages[2]) as stage:
        out = {"equal_samples": ns, "matched_cells": n, "tests": {}}
        with ThreadPoolExecutor(4) as pool:
            future = {pool.submit(measure, *case): k for k, case in jobs.items()}
            results = {}
            for j, job in enumerate(as_completed(future)):
                results[future[job]] = job.result()
                stage.update(j + 1, len(jobs))
        for label in sorted({k for k, i in results}):
            records = [results[label, i] for i in range(12)]
            obj = {name: sum(r[name] for r in records) for name in ("links", "pairs", "missing")}
            obj["tied"] = sum(r["ties"] > 1 for r in records)
            obj["records"] = records
            out["tests"][label] = obj
            print(label, obj["links"], obj["pairs"], flush=True)
        for a, b in zip(out["tests"]["original"]["records"], ref, strict=True):
            assert a["sequence"] == b["sequence"] and abs(a["score"] - b["best"]) < 1.0e-10
    with run.stage(stages[3]):
        out["additional"] = outside(*args)
        (HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    return out
