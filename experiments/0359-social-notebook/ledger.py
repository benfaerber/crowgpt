"""Verified aggregates for the local social timing notebook."""

import os
import sys
from pathlib import Path

os.environ.update(
    CUDA_VISIBLE_DEVICES="", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1"
)
HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0340-social-timing"),
    str(HERE.parents[1] / "crowgpt" / "src"),
]

sys.path[:0] = [
    str(HERE.parent / k)
    for k in (
        "0343-voice-check",
        "0356-continuous-rooks",
        "0357-audio-confidence",
        "0360-overlapping-birds",
        "0361-two-voices",
        "0362-mixture-listener",
        "0358-unheard-dates",
    )
]

import json
from urllib.parse import urlsplit

import numpy as np
from choruses import group_graph
from rooks import DATA, by_day, features, load
from triangulate import stats

OUT = DATA / "experiments" / HERE.name
YEARS = (2020, 2022)
RULES = ("individual", "groups", "combined", "later")


def results(folder, name="results"):
    return json.loads((HERE.parent / folder / (name + ".json")).read_text())


def calendar(g, files):
    dates = sorted({s[:8] for s in files})
    a = by_day(g, files)
    b = np.stack([group_graph(g, {k: v for k, v in files.items() if k[:8] == d}) for d in dates])
    assert (b.sum(0) == group_graph(g, files)).all()
    return dates, a, b.astype(int)


def counts(a, b, k):
    if k == "individual":
        return a
    if k == "later":
        return a[[0, 2, 1]]
    if k == "combined":
        return a + b
    if k == "groups":
        return b
    raise KeyError(k)


def verify(g, a, b, ref):
    check = {}
    for k in RULES:
        z = counts(a.sum(0), b.sum(0), k)
        r, h = stats(g, z)
        m = features(z)[0]
        np.fill_diagonal(m, -1)
        winner = m.argmax(1)
        unique = (m == m.max(1)[:, None]).sum(1) == 1
        win = [int(j) if unique[i] else -1 for i, j in enumerate(winner)]
        check[k] = {
            "first": int(h.sum()),
            "top": win,
            "rank": float(r),
            "calls": int(z[0].trace()),
            "pairs": int(z[1].sum() // 2),
        }
        if k in ref:
            assert h.sum() == ref[k]["top"] and np.isclose(r, ref[k]["rank"])
    return check


def pack(g, files, ref):
    dates, a, b = calendar(g, files)
    q = verify(g, a, b, ref)
    days = []
    ii, jj = np.triu_indices(g.size, 1)
    for day, x, y in zip(dates, a, b):
        deleted = verify(g, a.sum(0, keepdims=True) - x, b.sum(0, keepdims=True) - y, {})
        days.append(
            {
                "date": day,
                "without": {k: d["top"] for k, d in deleted.items()},
                "n": np.diag(x[0]).tolist(),
                "p": np.diag(y[0]).tolist(),
                "starts": x[1, ii, jj].tolist(),
                "later": x[2, ii, jj].tolist(),
                "groups": y[1, ii, jj].tolist(),
            }
        )
    return {
        "birds": list(g.names),
        "partners": [list(g.partners.get(i, ())) for i in range(g.size)],
        "days": days,
        "check": q,
    }


def graph_data(files, groups):
    summary = results("0360-overlapping-birds", "triangulate")
    graphs = [pack(groups[y], files[y], summary[str(y)]) for y in YEARS]
    for k in RULES[:3]:
        assert sum(z["check"][k]["first"] for z in graphs) == summary["pooled"][k]["top"]
    assert sum(z["check"]["individual"]["calls"] for z in graphs) == 10621
    assert sum(z["check"]["individual"]["pairs"] for z in graphs) == 1574
    assert sum(z["check"]["groups"]["pairs"] for z in graphs) == 587
    return graphs, summary["pooled"]


def mixed_counts(result):
    actual = []
    control = []
    for y in YEARS:
        row = result[str(y)]["subsets"]["all"]
        actual.append(row["mixed"]["hits"])
        control.append(row["alone"]["hits"])
    hits = np.sum(actual, axis=0)
    return {
        "exact": int(hits[2]),
        "one": int(hits[1]),
        "total": int(hits.sum()),
        "control": int(np.sum(control, axis=0)[2]),
        "date": result["pooled"]["means"]["mixed"],
    }


def pipeline():
    active = results("0357-audio-confidence")["pooled"]["primary"]
    model = results("0362-mixture-listener")
    dev = mixed_counts(model)
    assert (active["ref"], active["accepted"], active["both_right"]) == (1273, 291, 166)
    assert (dev["exact"], dev["total"], dev["control"]) == (165, 383, 113)
    state = {"dev": {"stream": active, "marked": dev}}
    held = HERE.parent / "0358-unheard-dates" / "results.json"
    if held.exists():
        fresh = json.loads(held.read_text())
        state["fresh"] = {
            "stream": fresh["exchanges"]["pooled"]["primary"],
            "marked": mixed_counts(fresh["overlap"]),
            "hours": fresh["seconds"] / 3600,
        }
        audit = held.with_name("audit.json")
        if audit.exists():
            per_colony = json.loads(audit.read_text())["quarter"].values()
            state["fresh"]["quarter"] = {
                "right": sum(v["paired_hits"][1] for v in per_colony),
                "count": sum(v["selected"] for v in per_colony),
                "days": sum(v["dates"] for v in per_colony),
                "pairs": sum(v["pairs"] for v in per_colony),
            }
    return state


def build():
    data = load()
    graphs, summary = graph_data(*data)
    return {"groups": graphs, "summary": summary, "listener": pipeline()}, data


def assemble(study):
    page = (HERE / "notebook.html").read_text()
    for title, url in study["credits"]:
        link = urlsplit(url)
        if not (title and link.scheme == "https" and link.hostname):
            raise ValueError("Invalid credit link")
    for token, source in (
        ("/* sheet */", (HERE / "sheet.css").read_text()),
        ("/* behavior */", (HERE / "behavior.js").read_text()),
        ("__STUDY__", json.dumps(study, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")),
    ):
        assert page.count(token) == 1
        page = page.replace(token, source)
    return page
