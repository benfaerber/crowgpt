import csv
import hashlib
import io
import json
import os
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import numpy as np
from scipy.stats import fisher_exact

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()
SOURCE = DATA / "research" / "outside-finch-voice-memory"
FILE = SOURCE / "release.zip"
END = {"SO": "SovsSo_8v8_d2", "DC": "DCvsDC_6v6_d2"}


@dataclass(frozen=True)
class Trial:
    when: datetime
    date: str
    idx: int
    listener: str
    speaker: str
    call: str
    filename: str
    task: str
    target: bool
    wait: int
    condition: str
    rt: float
    feedback: int


def parse(row):
    call = row["Stimulus Call Type"]
    stem = Path(row["Stimulus File"]).stem
    voice = row["Stimulus Vocalizer"]
    assert call in END and stem.upper().startswith(call + "_") and voice in stem
    target = row["Stimulus Class"] == "Rewarded"
    wait = int(row["Interrupt"] == "False")
    assert row["Stimulus Class"] in {"Rewarded", "Nonrewarded"}
    assert row["Interrupt"] in {"True", "False"} and row["Reward"] in {"True", "False"}
    assert bool(target and wait) == (row["Reward"] == "True")
    raw = row["RT"]
    assert (raw in ("nan", "")) == bool(wait)
    if wait:
        rt = np.nan
    else:
        h, m, s = map(float, raw.split()[-1].split(":"))
        rt = h * 3600 + m * 60 + s
    return Trial(
        datetime.fromisoformat(row["Time"]),
        row["Date"],
        int(row["Trial"]),
        row["Subject"],
        voice,
        call,
        stem,
        row["Test Context"],
        target,
        wait,
        row["Condition"],
        rt,
        int(row["Informative Trials Seen"]),
    )


def trials():
    assert (
        hashlib.sha256(FILE.read_bytes()).hexdigest()
        == "c2a296ea0927712cad1a3f017a698d05a4053fad51557021d00b90764724a453"
    )
    with zipfile.ZipFile(FILE) as z:
        key = z.namelist()[0] + "TrialData.csv"
        rows = [parse(r) for r in csv.DictReader(io.StringIO(z.read(key).decode("utf-8-sig")))]
    assert len(rows) == 129153
    return rows


def control(rows):
    by = defaultdict(list)
    ids = defaultdict(set)
    dates = defaultdict(list)
    previous = {}
    for r in rows:
        if r.listener in previous:
            assert previous[r.listener] < r.when
        previous[r.listener] = r.when
        dates[r.listener, r.date].append(r.idx)
        if r.condition == "None" and r.task == END[r.call]:
            by[r.call, r.listener].append((int(r.target), r.wait))
            ids[r.call].add(r.listener)
    out = {
        "trials": len(rows),
        "subjects": len(previous),
        "sessions": len(dates),
        "noncalendar": sum(r.date != r.when.date().isoformat() for r in rows),
        "irregular_index": sum(v != list(range(len(v))) for v in dates.values()),
    }
    tests = {}
    for c in END:
        vals = []
        for b in sorted(ids[c]):
            table = np.zeros((2, 2), int)
            for t, w in by[c, b]:
                table[t, w] += 1
            vals.append(fisher_exact(table, alternative="greater").pvalue)
        tests[c] = {"listeners": len(vals), "passing": sum(float(x) < 0.05 / len(vals) for x in vals)}
    complete = ids["DC"] & ids["SO"]
    out.update({"complete": len(complete), "tests": tests})
    return complete, out


@dataclass(frozen=True)
class Pair:
    listener: str
    speaker: str
    first_type: str
    old: bool
    new: bool
    earlier: tuple
    later: tuple


def both(rows):
    log = defaultdict(list)
    for r in rows:
        log[r.listener, r.speaker, r.call].append(r)
    assert all(len({r.target for r in trials}) == 1 for trials in log.values())
    pairs = []
    for b, s, c in sorted(log):
        if c != "SO" or (b, s, "DC") not in log:
            continue
        a, z = sorted((log[b, s, "SO"], log[b, s, "DC"]), key=lambda r: r[0].when)
        prior = tuple(r for r in a if r.when < z[0].when)
        assert prior and z[0].call != a[0].call
        pairs.append(Pair(b, s, a[0].call, a[0].target, z[0].target, prior, tuple(z)))
    return pairs


def before_feedback(seq):
    k = next((i for i, q in enumerate(seq) if q.wait), len(seq))
    return seq[: k + 1]


def flips(v):
    # The contrasts are rational numbers. Keep ties within roundoff.
    s = np.zeros(1)
    for w in v:
        s = np.r_[s + w, s - w]
    return {
        "at_least": int((s >= sum(v) - 1.0e-10).sum()),
        "n": len(s),
        "upper": float(np.mean(s >= sum(v) - 1.0e-10)),
    }


def effects(pairs, get, reference=False):
    stats = defaultdict(lambda: defaultdict(list))
    tally = np.zeros((2, 2, 2), int)
    for p in pairs:
        seq = get(p)
        if not seq:
            continue
        a, b = int(p.old), int(p.new)
        tally[a, b, 0] += sum(e.wait for e in seq)
        tally[a, b, 1] += len(seq)
        stats[p.listener][a, b].append(np.mean([e.wait for e in seq]))
    vals = []
    for k in sorted(stats):
        if len(stats[k]) < 4:
            continue
        m = np.array([[np.mean(stats[k][a, b]) for b in range(2)] for a in range(2)])
        vals.append([m[1].mean() - m[0].mean(), m[:, 1].mean() - m[:, 0].mean()])
    out = {"cells": tally.tolist(), "complete": len(vals)}
    if vals:
        for tag, v in zip(("old", "new"), np.array(vals).T, strict=True):
            out[tag] = {
                "mean": float(v.mean()),
                "positive": int((v > 0).sum()),
                "negative": int((v < 0).sum()),
                "by_listener": v.tolist(),
            }
            if reference:
                out[tag].update(flips(v))
    return out


def main():
    data = trials()
    complete, out = control(data)
    pairs = both(data)
    count = Counter(p.speaker for p in pairs)
    base = [p for p in pairs if count[p.speaker] == out["subjects"]]
    assert len(base) == 120 and len(pairs) == 144 and len(count) == 12
    out["pairs"] = len(pairs)
    out["first_stage_mismatch"] = sum(p.later[0].feedback != 0 for p in pairs)
    for key, seq in [
        ("primary", base),
        ("complete_only", [p for p in base if p.listener in complete]),
        ("all_pairs", pairs),
        ("SO_first", [p for p in base if p.first_type == "SO"]),
        ("DC_first", [p for p in base if p.first_type == "DC"]),
    ]:
        out[key] = effects(seq, lambda p: p.later[:1], True)
    for k, f in [
        ("prior", lambda p: p.earlier[-10:]),
        ("second", lambda p: p.later[1:2]),
        ("third", lambda p: p.later[2:3]),
        ("4_6", lambda p: p.later[3:6]),
        ("7_10", lambda p: p.later[6:10]),
        ("no_feedback", lambda p: before_feedback(p.later)),
    ]:
        out[k] = effects(base, f)
    (HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    return out
