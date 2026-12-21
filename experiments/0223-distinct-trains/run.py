"""Test early vs late intervals on the surviving candidate recordings."""

from collections import Counter

import numpy as np
from distinct import align, graph, one_per, rows
from matches import HERE, save
from sklearn.metrics import roc_auc_score

# isort: split
from archive import stats
from reporting import stats_set


def scores(g):
    rows = [r for r in g if r["off"]]
    summary = {
        "n": len(g),
        "mentions": sum(r["mention"] is True for r in g),
        "described": sum(r["mention"] is not None for r in g),
        "positive": sum(r["score"] > 0 for r in g),
    }
    if g:
        summary["median"] = float(np.median([r["score"] for r in g]))
    for key in ("nearest", "best", "average"):
        summary[key] = stats([(r["who"], r["score"], r[key]) for r in rows])
    return summary


def main():
    x = align()
    skipped, duplicates = graph()
    assert len([r for r in x if r["a"] == r["b"] and r["wave"] > 0.99]) == 121
    g = rows()
    high = [r for r in g if r["kind"] == "candidate"]
    clear = [r for r in high if r["grade"] == "R"]
    ok = [r for r in high if r["grade"] in "RP"]
    us = [r for r in high if r["species"] == "american-crow"]
    auc = [r for r in high if r["grade"] in "RX"]
    out = {
        "removed_prior": len(skipped),
        "removed_internal": len(duplicates),
        "linked_pairs": len(
            {
                tuple(sorted((r["a"], r["b"])))
                for r in x
                if r["linked"] and r["a"] != r["b"]
            }
        ),
        "species_clear": dict(Counter(r["species"] for r in clear)),
        "auc_clear_vs_incompatible": float(
            roc_auc_score([r["grade"] == "R" for r in auc], [r["score"] for r in auc])
        ),
    }
    print(out)
    out["model"] = {}
    out["timing"] = {}
    for label, h in [
        ("all", high),
        ("clear", clear),
        ("possible", [r for r in high if r["grade"] == "P"]),
        ("incompatible", [r for r in high if r["grade"] == "X"]),
        ("compatible", ok),
        ("american", us),
        ("american_clear", [r for r in us if r["grade"] == "R"]),
        (
            "american_unseen_clear",
            [r for r in us if r["grade"] == "R" and not r["seen_person"]],
        ),
        ("other_clear", [r for r in clear if r["species"] != "american-crow"]),
        ("unseen_clear", [r for r in clear if not r["seen_person"]]),
        ("novel_one", one_per([r for r in high if not r["similar"]])),
        ("novel_one_clear", one_per([r for r in clear if not r["similar"]])),
        ("classifier", [r for r in high if r["score"] > 0]),
        ("both", [r for r in clear if r["score"] > 0]),
        ("both_unseen", [r for r in clear if r["score"] > 0 and not r["seen_person"]]),
        ("clear_mentioned", [r for r in clear if r["mention"]]),
        ("clear_unmarked", [r for r in clear if r["mention"] is False]),
        ("weak", [r for r in g if r["kind"] == "weak"]),
    ]:
        out["timing"][label] = q = stats_set(h, label in ("all", "clear"))
        out["model"][label] = m = scores(h)
        t = q.get("slowing", {})
        a = m["nearest"]
        print(
            label,
            q["n"],
            q["contributors"],
            np.round(t.get("difference", []), 2),
            t.get("tail"),
            "logit+",
            m["positive"],
            "near",
            a["n"],
            a.get("positive"),
            a.get("days"),
            "mention",
            m["mentions"],
            m["described"],
        )
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
