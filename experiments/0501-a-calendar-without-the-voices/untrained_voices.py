import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / "0500-whats-in-a-filename"),
    str(HERE.parent / "0499-same-sounds-different-history"),
]
import sounds_in_common as sic  # isort: skip
import twins as tw  # isort: skip

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np

ll = sic.ll
ov = tw.ov
sc = sic.sc
Run = ll.Run


def restrictions(a, f):
    named = ~np.char.startswith(a["voice"], "Unknown")
    voices = named & ~f["ever_pair"]
    complete = named & f["complete"] & ~f["ever_uncertain"]
    return {
        "all": np.ones(len(named), bool),
        "filename": ~f["ever_file"],
        "named": named,
        "voice": voices,
        "short": voices & ~f["ever_short_type"],
        "opening": complete & ~f["ever_first_anywhere"],
        "any": complete & ~f["ever_shared"],
        "prior_pair": named & ~f["prior_pair"],
        "prior_opening": named & f["complete"] & ~f["prior_first_anywhere"] & ~f["prior_uncertain"],
        "prior_any": named & f["complete"] & ~f["prior_shared"] & ~f["prior_uncertain"],
    }


def once(keys, ids, mask):
    use = np.flatnonzero(mask)
    _, take = np.unique(np.column_stack([keys[use], ids[use]]), axis=0, return_index=True)
    out = np.zeros(len(mask), bool)
    out[use[take]] = True
    return out


def matched(keys, base, sub, seed):
    rng = np.random.default_rng(seed)
    select = np.zeros(len(keys), bool)
    assert np.all(~sub | base)
    idx = np.flatnonzero(base)
    groups = defaultdict(list)
    for i in idx:
        groups[keys[i]].append(i)
    n = np.bincount(keys[sub], minlength=12 * 121)
    for k, v in groups.items():
        select[rng.choice(v, n[k], replace=False)] = True
    assert np.array_equal(np.bincount(keys[select], minlength=len(n)), n)
    return select


def ids_and_order(a):
    reference = a["last"] & (a["index"] == 0)
    rng = np.random.default_rng(478)
    out = {}
    present = np.zeros((12, 11), bool)
    for i in range(12):
        chronological = a["goal"][reference & (a["bird"] == i)]
        ids = np.unique(chronological)
        assert len(ids) == len(chronological)
        present[i, ids] = True
        out[i] = (ids, np.argsort(chronological).argsort(), rng.permutation(len(ids)))
        assert np.array_equal(ids[out[i][1]], chronological)
    return out, present


def table(keys, peck, mask):
    def count(m):
        return np.bincount(keys[m], minlength=12 * 121).reshape(12, 11, 11)

    n = count(mask)
    w = count(mask & (peck == 0))
    return np.divide(w, n, out=np.full(w.shape, np.nan), where=n > 0), n


def inputs(a, f):
    labels, present = ids_and_order(a)
    base = a["last"] & a["keep"] & (a["goal"] != a["call"]) & present[a["bird"], a["call"]]
    keys = (a["bird"] * 11 + a["goal"]) * 11 + a["call"]
    masks = {k: v & base for k, v in restrictions(a, f).items()}
    masks["one_per_opening"] = once(keys, f["opening"], masks["voice"] & (f["opening"] >= 0))
    for seed in range(3):
        masks[f"size_control_{seed}"] = matched(keys, base, masks["voice"], 5010 + seed)
    scores = {}
    details = {}
    counts = {}
    for tag, v in masks.items():
        scores[tag], n = table(keys, a["peck"], v)
        counts[tag] = n
        details[tag] = {
            "trials": int(v.sum()),
            "cells": int((n > 0).sum()),
            "by_call": n.sum((0, 1)).tolist(),
            "cells_by_call": (n > 0).sum((0, 1)).tolist(),
            "by_bird": n.sum((1, 2)).tolist(),
        }
    n = counts["voice"]
    scores["counts"] = n.astype(float)
    scores["presence"] = (n > 0).astype(float)
    scores["peer"] = np.full(n.shape, np.nan)
    for b in range(12):
        z = np.delete(scores["all"], b, axis=0)
        avg = np.nansum(z, axis=0) / np.maximum(1, np.isfinite(z).sum(0))
        scores["peer"][b] = np.where(n[b] > 0, avg, np.nan)
    tasks = {}
    for b, (ids, order, shuffle) in labels.items():
        for name, v in scores.items():
            x = v[b][np.ix_(ids, ids)]
            np.fill_diagonal(x, np.nan)
            tasks[name, b] = (x, order, shuffle)
    return tasks, details


def run_all(tasks, st):
    records = {}
    with ThreadPoolExecutor(4) as pool:
        jobs = {pool.submit(sc.measure, *args): k for k, args in tasks.items()}
        for j, h in enumerate(as_completed(jobs)):
            records[jobs[h]] = h.result()
            st.update(j + 1, len(tasks))
    results = {}
    for tag in sorted({k for k, _ in tasks}):
        rows = [records[tag, i] for i in range(12)]
        results[tag] = {k: sum(t[k] for t in rows) for k in ("links", "pairs", "missing")}
        results[tag].update(tied=sum(t["ties"] > 1 for t in rows), records=rows)
    return results


def main():
    job = Run("0501 Calendar without rewarded voices", ["filter", "search", "compare"])
    with job.stage("filter"):
        a = ll.cached()
        f = sic.load()
        tasks, info = inputs(a, f)
        sc.walk(np.eye(3))
    with job.stage("search") as st:
        out = run_all(tasks, st)
    with job.stage("compare"):
        ref = json.loads((sc.HERE / "results.json").read_text())["tests"]
        for tag, w in (("all", "original"), ("filename", "never_paid")):
            for t, u in zip(out[tag]["records"], ref[w]["records"], strict=True):
                assert t["sequence"] == u["sequence"] and t["ties"] == u["ties"]
        z = out["voice"]
        passed = (
            z["links"] >= 40
            and z["pairs"] >= 0.65 * 650
            and all(z[c] > out[t][c] for c in ("links", "pairs") for t in ("counts", "presence", "peer"))
        )
        result = {"types": ll.CLASSES, "coverage": info, "tests": out, "passes": passed}
        (HERE / "results.json").write_text(json.dumps(result, indent=1, allow_nan=False) + "\n")
    return result
