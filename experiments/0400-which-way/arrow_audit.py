"""Independent binary line reader and vectorized recount of directed responses."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0396-live-and-replayed"),
    str(HERE.parent / "0397-which-side-listens"),
]
import call_tables as c  # isort: skip
import study_design as sd  # isort: skip
import listening as ls  # isort: skip
import rhythm as r  # isort: skip
import csv
import hashlib
import io
import zipfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
import pairsets as ps


def codebook(sid, keys):
    def token(key):
        return hashlib.sha256(f"400/{sid}/{key}".encode()).digest()

    return sorted(keys, key=token)


def timeline(path, sid):
    """Decode just the current start, day, source ID and two coverage flags."""
    with zipfile.ZipFile(c.EVENTS) as z, z.open(path) as f:
        header = f.readline().decode().strip().split(",")
        fields = [
            "start_time_sec_since_light",
            "caller_id",
            "day_number",
            "next_call_missing_data",
            "previous_call_missing_data",
        ]
        assert [header.index(k) for k in fields] == [2, 4, 6, 9, 12]
        raw = []
        for line in f:
            # No quoted fields in this prefix of the release. Ignore other columns.
            cols = line.split(b",", 13)
            assert len(cols) == 14 and b'"' not in b"".join(cols[:13])
            assert cols[9] in (b"True", b"False") and cols[12] in (b"True", b"False")
            raw.append(
                (
                    int(cols[6]),
                    round(float(cols[2]) * 1e6),
                    cols[4].decode(),
                    cols[12] == b"True",
                    cols[9] == b"True",
                )
            )
    raw.sort()
    order = codebook(sid, {row[2] for row in raw})
    assert len(order) == 2
    rows = np.array([(day, t, order.index(x), a, b) for day, t, x, a, b in raw], dtype=np.int64)
    day, t, side, prev, nxt = rows.T
    changes = (day[1:] != day[:-1]) | (t[1:] != t[:-1])
    groups = np.r_[0, np.cumsum(changes)]
    first = np.r_[0, np.flatnonzero(changes) + 1]
    before = np.maximum.reduceat(prev, first)
    after = np.maximum.reduceat(nxt, first)
    cut = (np.diff(day[first]) > 0) | (before[1:] > 0) | (after[:-1] > 0)
    epoch = np.r_[0, np.cumsum(cut)][groups]
    unique = np.r_[True, changes | (side[1:] != side[:-1])]
    assert (np.diff(day) >= 0).all()
    return order, tuple(v[unique].copy() for v in (day, t, side, epoch))


def response(times, initiators, recipient, controls=False):
    """At each start or alternative time measure a reply and the preceding quiet."""
    pos = np.searchsorted(recipient, times)
    with_end = np.r_[-(10**13), recipient, 10**13]
    age = times - with_end[pos]
    delay = with_end[pos + 1] - times
    bins = np.digitize(age, np.array([2, 3, 4, 6, 8, 12, 20, 40]) * 10**6)
    reply = (delay >= 100_000) & (delay <= 800_000)
    if controls:
        idx = np.searchsorted(initiators, times)
        prev = np.r_[-(10**13), initiators][idx]
        possible = (times - prev >= 2_000_000) & (age >= 2_000_000)
    else:
        possible = (delay > 0) & (age >= 2_000_000)
    return bins, reply, possible


def audit(t, s, g):
    assert len(t) == len(s) == len(g)
    # Separate segments by much more than the maximum control offset.
    cuts = np.r_[0, np.flatnonzero(np.diff(g)) + 1, len(t)]
    idx = np.repeat(np.arange(len(cuts) - 1), np.diff(cuts))
    x = t + idx * 10**12
    assert (np.diff(x) >= 0).all()
    answers = []
    for target in [0, 1]:
        initiators = x[s != target]
        recipient = x[s == target]
        _, all_replies, _ = response(initiators, initiators, recipient)
        i = np.flatnonzero(s != target)
        within = x[cuts[idx[i] + 1] - 1] - x[i] >= 800_000
        start = (np.diff(initiators, prepend=-(10**13)) >= 2_000_000) & (i != cuts[idx[i]]) & within
        bins, replies, valid = response(initiators, initiators, recipient)
        times = np.flatnonzero(start & valid)
        count = 0
        hit = 0
        background = 0.0
        for j in range(0, len(times), 384):
            loc = times[j : j + 384]
            rows = idx[i[loc]]
            offsets = np.arange(-120, 121)
            query = initiators[loc, None] + offsets[np.abs(offsets) >= 6] * 500000
            lo = x[cuts[rows]] + 2_000_000
            hi = x[cuts[rows + 1] - 1] - 800_000
            ages, y, possible = response(query, initiators, recipient, True)
            ok = possible & (query >= lo[:, None]) & (query <= hi[:, None]) & (bins[loc, None] == ages)
            n = ok.sum(1)
            matched = n > 0
            count += int(matched.sum())
            hit += int(replies[loc[matched]].sum())
            background += float(((y & ok).sum(1)[matched] / n[matched]).sum())
        assert count > 0
        answers.append(
            {
                "matched": count,
                "initial": len(times),
                "hits": hit,
                "actual": hit / count,
                "excess": (hit - background) / count,
                "replies": int(all_replies.sum()),
                "rate": float(all_replies.mean()),
                "calls": len(recipient),
            }
        )
    return answers


def restricted(data):
    day, t, s, g = data
    clock = day * 50_400_000_000 + t - 37_800_000_000
    use = (clock > 0) & (t < 50_400_000_000) & (clock < 7 * 12_600_000_000)
    return t[use], s[use], g[use]


def reversed_clock(t, s, g):
    return -t[::-1], s[::-1], g[-1] - g[::-1]


def evaluate(sid, path, mode):
    keys, raw = timeline(path, sid)
    _, t, s, g = raw
    out = {"n": len(t)}
    if mode == "observed":
        first = audit(t, s, g)
        result = {
            "check": first,
            "restricted": ls.compare(*restricted(raw)),
            "reverse": ls.compare(*reversed_clock(t, s, g)),
        }
    else:
        reply = ls.compare(t, s, g)
        shift = r.run(t, s, g, 400000 + sid, draws=999)
        n, v = r.estimates(shift)
        result = {
            "control": reply,
            "eligible": int(n[0]),
            "gain": float(v[0]),
            "rotation": float(v[1:].mean()),
        }
    return mode, sid, keys, {**out, **result}


def compare(sid, pair, report, fresh):
    """The side lookup and previous answers enter only here."""
    expected = report["sessions"][str(sid)]
    for key, j in zip(pair, fresh["check"], strict=True):
        old = expected["receivers"][sorted(pair).index(key)]
        assert old["initiations"] == j["initial"] and old["matched"] == j["matched"]
        assert old["replies"] == j["hits"]
        for k in ("actual", "excess"):
            np.testing.assert_allclose(old[k], j[k], rtol=0, atol=1e-10)


def margin(row, k):
    def gap(tag, metric):
        return row[tag][k][metric] - row[tag][1 - k][metric]

    return {
        **{name: gap("check", name) for name in ("excess", "actual", "replies", "rate", "calls")},
        **{name: gap(name, "excess") for name in ("reverse", "restricted")},
    }


def inspect_controls(data):
    result = {}
    for key, group in data.items():
        both = np.array([[d["excess"] for d in v["control"]] for v in group.values()])
        small = both.min(1)
        diff = np.array([v["gain"] - v["rotation"] for v in group.values() if v["eligible"] >= 25])
        result[key] = {
            "n": len(group),
            "calls": sum(q["n"] for q in group.values()),
            "mean": float(both.mean()),
            "range": np.quantile(both, [0, 1]).tolist(),
            "weak": float(small.mean()),
            "above_5": int((small > 0.05).sum()),
            "above_0": int((small > 0).sum()),
            "rhythm_n": len(diff),
            "rhythm_positive": int((diff > 0).sum()),
            "rhythm_excess": float(diff.mean()) if len(diff) else None,
            "sessions": dict(sorted(group.items())),
        }
    return result


def replay_map():
    with zipfile.ZipFile(c.EVENTS) as z:
        rows = csv.DictReader(io.StringIO(z.read("processed_data/OneSided_Map.csv").decode()))
        pairs = {row["partner_id"]: row["partner_id2"].split("_") for row in rows}
    design, keys = sd.book()
    out = {}
    for k, (mode, (focal, *_)) in design.items():
        if mode != "yoked":
            continue
        sid, bird = pairs[keys[k][1]]
        source = int(sid)
        assert bird in keys[source]
        out[k] = (source, bird, keys[source][1 - keys[source].index(bird)])
    assert len(out) == len(pairs) == 15
    return out


def summarize(data):
    key = replay_map()
    design, _ = sd.book()

    def fmt(ids, col):
        totals = Counter()
        for k in ids:
            totals[col[k]] += 1
        return {"n": len(totals), "reused": sum(int(n > 1) for n in totals.values())}

    sources = {k: v[0] for k, v in key.items()}
    voices = {k: v[:2] for k, v in key.items()}
    parts = {k: v[1][0] for k, v in design.items()}
    contrast = []
    for s in sorted(set(sources.values())):
        x = min(v["excess"] for v in data[s]["check"])
        control = np.mean([min(v["excess"] for v in data[k]["check"]) for k in key if sources[k] == s])
        contrast.append(x - control)
    return {
        "original_sessions": fmt(key, sources),
        "voices": fmt(key, voices),
        "living": fmt(key, parts),
        "same_subject": sum(parts[k] == p for k, (s, b, p) in key.items()),
        "contrasts": ps.signs(contrast),
    }


def calculate(raw, progress):
    jobs = []
    with zipfile.ZipFile(c.EVENTS) as z:
        for name in z.namelist():
            if "/call_latencies_" not in name:
                continue
            sid = int(name.rsplit("_", 1)[-1].split(".")[0])
            if "channelswapped" in name:
                jobs.append((sid, name, "swapped"))
            elif "insilico" in name:
                jobs.append((sid, name, "simulated"))
            elif name in c.members(z) and 27 <= sid < 5000:
                jobs.append((sid, name, "observed"))
    design, labels = sd.book()
    controls = {"swapped": {}, "simulated": {}}
    data = {}
    keys = {}
    with ProcessPoolExecutor(4) as pool:
        work = [pool.submit(evaluate, *args) for args in jobs]
        for n, job in enumerate(as_completed(work)):
            mode, sid, pair, z = job.result()
            if mode == "observed":
                compare(sid, pair, raw, z)
                data[sid] = z
                keys[sid] = pair
            else:
                if mode == "swapped":
                    left, right = divmod(sid % 10000, 100)
                    assert set(pair) == {labels[left][0], labels[right][1]}
                controls[mode][sid] = z
            progress.update(n + 1, len(jobs))
    assert len(data) == 59 and len(controls["swapped"]) == 14 and len(controls["simulated"]) == 40
    scores = {"recounted": len(data), "source": summarize(data), "controls": inspect_controls(controls)}
    sides = {}
    for kind in ("fixed", "random", "yoked"):
        ids = [sid for sid in sorted(data) if design[sid][0] == kind]
        side = {s: keys[s].index(labels[s][0]) for s in ids}
        margins = {s: margin(data[s], side[s]) for s in ids}
        sides[kind] = {
            "count": len(ids),
            "respondent_first": sum(k == 0 for k in side.values()),
            "correct": {k: sum(row[k] > 1e-12 for row in margins.values()) for k in margins[ids[0]]},
            "margins": margins,
        }
    scores["direction"] = sides
    return scores
