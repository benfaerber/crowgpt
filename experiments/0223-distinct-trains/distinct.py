"""Cull acoustic duplicates and attach the frozen review and side information."""

import json
import re
import sqlite3
from collections import defaultdict

from matches import OUT, F, catalog, graded, index, selected


def align():
    return json.loads((OUT / "align.json").read_text())


def graph():
    touch = defaultdict(set)
    prior = set()
    for r in align():
        if not r["linked"]:
            continue
        touch[r["a"]].add(r["b"])
        touch[r["b"]].add(r["a"])
        if r["prior"]:
            prior.add(r["b"])
    skipped = set()
    duplicates = set()
    seen = set()
    for i in touch:
        if i in seen:
            continue
        todo = [i]
        component = set()
        while todo:
            node = todo.pop()
            if node not in component:
                component.add(node)
                todo.extend(touch[node])
        seen.update(component)
        if prior & component:
            skipped.update(component - prior)
        else:
            duplicates.update(component - {min(component)})
    return skipped, duplicates


def metadata():
    g = [r for r in catalog() if r["prior"]]
    return {(r["who"], r["date"]) for r in g if r["date"]}, {
        r["group"] for r in g if r["group"]
    }


def remarks(key, db):
    row = db.execute(
        "select raw, call_type from recordings where id=? and source in ('macaulay','xeno_canto')",
        (key,),
    ).fetchone()
    if row is None:
        return None
    obj = json.loads(row[0] or "{}")
    notes = (
        " ".join(
            str(obj.get(k) or "") for k in ["rmk", "type", "mediaNotes", "caption"]
        )
        + " "
        + (row[1] or "")
    )
    return bool(re.search(r"rattl", notes.lower())) if notes.strip() else None


def rows():
    skip, others = graph()
    days, groups = metadata()
    data = index()
    labels = {r["id"]: r for r in graded() if r["kind"] != "control"}
    preds = {r["id"]: r for r in json.loads((OUT / "predictions.json").read_text())}
    weak = {i for i, u in labels.items() if u["kind"] == "weak"}
    low = selected([r for r in data if r["id"] in weak], lambda t: True)
    g = []
    db = sqlite3.connect(f"file:{F.DATA}/corvid.db?mode=ro", uri=True)
    for r in selected(data) + low:
        i = r["id"]
        q = labels[i]
        assert r["train"] == q["train"]
        if i in skip or i in others:
            continue
        match = (r["who"], r["date"]) in days or r["group"] in groups
        g.append(r | q | preds[i] | {"similar": match, "mention": remarks(i, db)})
    db.close()
    return g


def distinct():
    return [r for r in rows() if r["kind"] == "candidate"]


def one_per(g):
    seen = set()
    out = []
    for r in sorted(g, key=lambda r: r["id"]):
        if r["who"] in seen:
            continue
        seen.add(r["who"])
        out.append(r)
    return out
