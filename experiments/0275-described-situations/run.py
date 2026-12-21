"""Freeze the single-reader coding and report availability of paired observations."""

import csv
import hashlib
from collections import Counter

from situations import HERE, OUT, by, digest, order, save, sources

DECK = "64d464f1343530ed58de512add00c470f04a54fdb778d9c8070d7901bfbe09bf"
VOTES = "f8df9171a423da65608ac80cf96b73cd2359da38314bb877617586c3256d01d9"


def reviewed():
    raw = sources()
    rows = order(raw)
    assert digest(rows) == DECK
    p = HERE / "review.tsv"
    assert hashlib.sha256(p.read_bytes()).hexdigest() == VOTES
    marks = csv.DictReader(p.read_text().splitlines(), delimiter="\t")
    h = []
    for r, v in zip(rows, marks, strict=True):
        assert int(v["no"]) == r["no"]
        if v["event"] == "-":
            assert v["party"] == v["posture"] == "-"
            continue
        assert v["event"] in ("R", "F", "P") and v["party"] in ("1", "M", "U")
        assert v["posture"] in ("A", "S", "U")
        h.append(r | {k: v[k] for k in ["event", "party", "posture"]})
    return raw, rows, h


def pairs(rows, a, b, known=False):
    out = []
    for h in by(rows, "who").values():
        for v in h:
            if v["event"] != a:
                continue
            for w in h:
                if w["event"] != b:
                    continue
                if known and (v["party"] == "U" or v["party"] != w["party"]):
                    continue
                out.append(
                    {
                        "who": v["who"],
                        "a": v["id"],
                        "b": w["id"],
                        "same_date": v["date"] == w["date"],
                    }
                )
    return {
        "comparisons": len(out),
        "contributors": len(by(out, "who")),
        "first": len(by(out, "a")),
        "second": len(by(out, "b")),
        "same_date": sum(r["same_date"] for r in out),
    }


def run():
    raw, rows, g = reviewed()
    z = {
        "terms": len(raw),
        "reviewed": len(rows),
        "people": len(by(rows, "who")),
        "classified": len(g),
        "unassigned": len(rows) - len(g),
        "deck_hash": DECK,
        "review_hash": VOTES,
    }
    for k, h in by(g, "event").items():
        z[k] = {
            "n": len(h),
            "people": len(by(h, "who")),
            "person_days": len(by(h, "who", "date")),
            "party": Counter(r["party"] for r in h),
            "posture": Counter(r["posture"] for r in h),
        }
    for a, b in ["RF", "RP", "PF"]:
        z[a + b] = {"all": pairs(g, a, b), "same_party": pairs(g, a, b, True)}
    save(OUT / "classified.json", g)
    save(HERE / "results.json", z)
    print(z)


if __name__ == "__main__":
    run()
