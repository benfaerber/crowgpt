"""Hold each session at equal weight, including windows with no onsets."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0400-which-way")]
import arrow_audit as audit  # isort: skip

import json
import zipfile
from concurrent.futures import ProcessPoolExecutor, as_completed

import excess_time as ex
import numpy as np

DURATIONS = (1, 5, 15, 30, 60, 120, 240, 480)


def accuracy(x):
    return float(np.mean((x > 1.0e-12) + 0.5 * (abs(x) <= 1.0e-12)))


def score(t, s, g, duration, receiver):
    (x, y, h), n = ex.windows(t, s, g, duration)
    if not n:
        return {"n": 0}
    z = ex.batches(x, y, h, n)
    both = (z[:, :, 4] > 0).all(1)
    out = {
        "n": n,
        "two": float(both.mean()),
        "any": float((z[:, :, 4] > 0).any(1).mean()),
        "none": float((z[:, :, 0].sum(1) == 0).mean()),
    }
    if receiver is not None:
        out["living"] = float(z[:, receiver, 4].mean())
        out["impossible"] = float(z[:, 1 - receiver, 4].mean())
        out["alone"] = float(out["living"] - out["two"])
    for size in (1, 25):
        available = (z[:, :, 0] >= size).all(1)
        name = str(size)
        out["coverage" + name] = float(available.mean())
        out["n" + name] = int(available.sum())
        if available.any():
            out["two" + name] = float(both[available].mean())
            if receiver is not None:
                a, b = z[available, receiver], z[available, 1 - receiver]
                out["adjusted" + name] = accuracy(a[:, 1] - b[:, 1])
                out["count" + name] = accuracy(a[:, 2] - b[:, 2])
                out["alone" + name] = float(np.mean((a[:, 4] > 0) & (b[:, 4] == 0)))
    return out


def row(k, where, group, listener, orig):
    if group == "swapped":
        _, (_, t, s, g) = audit.timeline(where, k)
    else:
        with np.load(where, allow_pickle=False) as f:
            t, s, g = (f[v] for v in ("t", "side", "segment"))
    detail = ex.detail(t, s, g)
    for z, v in zip(detail, orig, strict=True):
        assert z["n"] == v["matched"]
        assert abs(z["excess"] - v["excess"]) < 1e-10
    cuts, ends = ex.split(g)
    summary = {
        "span": float((t[ends - 1] - t[cuts]).sum() / ex.MINUTE),
        "measurements": detail,
        "receiver": listener,
        "group": group,
    }
    return k, summary, {str(d): score(t, s, g, d, listener) for d in DURATIONS}


def combine(table, subjects):
    keys = {k for k, v in table.items() if v["n"] > 0}
    if not keys:
        return {"n": 0}
    rows = [table[k] for k in sorted(keys)]
    out = {"n": len(rows), "windows": sum(v["n"] for v in rows)}
    for name in ("1", "25"):
        valid = [k for k in keys if table[k]["n" + name]]
        out["recordings" + name] = len(valid)
        out["eligible" + name] = sum(table[k]["n" + name] for k in valid)
        ids = {subjects[k] for k in valid if k in subjects}
        if ids:
            out["subjects" + name] = len(ids)
    for name in sorted(set().union(*rows) - {"n", "n25", "n1"}):
        vals = [v[name] for v in rows if name in v]
        out[name] = float(np.mean(vals))
    return out


def dataset():
    design, which, paths, _ = audit.sd.load()
    reference = json.loads((HERE.parent / "0397-which-side-listens" / "results.json").read_text())[
        "sessions"
    ]
    records = {}
    subjects = {}
    for k, path in paths.items():
        kind, ids = design[k]
        if kind == "live" and k <= 26:
            kind = "early"
        if k in which:
            subjects[k] = ids[0]
        records[k] = (path, kind, which.get(k), reference[str(k)]["receivers"])
    ctrl = json.loads((audit.HERE / "results.json").read_text())["controls"]["swapped"]["sessions"]
    with zipfile.ZipFile(audit.c.EVENTS) as z:
        for p in z.namelist():
            if "channelswapped" in p and "/call_latencies_" in p:
                k = p.rsplit("_", 1)[-1].split(".")[0]
                records[int(k)] = (p, "swapped", None, ctrl[k]["control"])
    assert len(records) == 118
    return records, subjects


def groups(complete):
    result = {}
    for group in sorted({d["group"] for d in complete.values()}):
        data = [d for d in complete.values() if d["group"] == group]
        positive = [[v["positive"] for v in z["measurements"]] for z in data]
        rates = [z["span"] / 60 for z in data]
        z = {
            "n": len(data),
            "two": sum(all(y) for y in positive),
            "directions": sum(sum(y) for y in positive),
            "hours_quartiles": np.quantile(rates, [0, 0.25, 0.5, 0.75, 1]).tolist(),
        }
        if data[0]["receiver"] is not None:
            living = sum(d["measurements"][d["receiver"]]["positive"] for d in data)
            z.update(living=living, impossible=z["directions"] - living, alone=living - z["two"])
        result[group] = z
    return result


def calculate(complete, scores, subjects):
    full = groups(complete)
    short = {}
    for group in full:
        ids = [k for k, v in complete.items() if v["group"] == group]
        short[group] = {
            str(d): combine({k: scores[k][str(d)] for k in ids}, subjects) for d in DURATIONS
        }
    check = short["yoked"]["60"]
    false = sum(full[k]["impossible"] for k in ("yoked", "fixed", "random"))
    return {
        "hour": check.get("adjusted25", 0) >= 0.8 and check.get("subjects25", 0) >= 8,
        "sustained": full["live"]["two"] >= 12
        and false <= 2
        and full["swapped"]["directions"] <= 2
        and full["yoked"]["alone"] >= 10,
        "false": false,
        "whole": full,
        "short": short,
        "one_hour": {k: t["60"] for k, t in sorted(scores.items()) if complete[k]["group"] == "yoked"},
        "sessions": dict(sorted(complete.items())),
    }


def run():
    work = audit.c.Run("0410 Time needed to assess replies", ["split", "score"])
    with work.stage("split") as stage:
        records, subjects = dataset()
        stage.update(1, 1)
    complete = {}
    scores = {}
    with work.stage("score") as stage, ProcessPoolExecutor(max_workers=5) as pool:
        tasks = [pool.submit(row, k, *values) for k, values in sorted(records.items())]
        for i, job in enumerate(as_completed(tasks), 1):
            k, z, t = job.result()
            complete[k] = z
            scores[k] = t
            stage.update(i, len(tasks))
    return calculate(complete, scores, subjects)
