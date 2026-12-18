"""Independent recount from the rows. Ignore the rank column when selecting common subjects."""

import csv
import json
import os
import sqlite3
from collections import defaultdict
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = (
    Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()
    / "research"
    / "outside-large-billed-crow-removal"
)


def dataset():
    headers = "CONDITION,EXPERIMENT_MONTH,SESSION,GROUP,ID,RANK,Total_Number_of_Behaviour"
    (f,) = [p for p in SOURCE.glob("*.csv") if p.read_text().splitlines()[0] == headers]
    c = sqlite3.connect(":memory:")
    c.execute(
        "create table counts (treatment text, month text, phase text, flock text, bird text, place integer, bouts integer, primary key (flock,month,treatment,phase,bird))"
    )
    with f.open() as fp:
        r = csv.reader(fp)
        next(r)
        c.executemany("insert into counts values(?,?,?,?,?,?,?)", r)
    # IDs recurring in both treatments over the archive, including months with an unpaired treatment.
    c.execute("""create temp view retained as
        select flock,bird from counts group by flock,bird having count(distinct treatment)=2""")
    assert c.execute("select count(*) from counts").fetchone()[0] == 132
    assert c.execute("select sum(bouts) from counts").fetchone()[0] == 1213
    assert c.execute("select count(*) from retained").fetchone()[0] == 6
    return c


def session_totals(c, places=None, common=True):
    where = "where 1=1"
    if places is not None:
        where += " and place in (" + ",".join("?" for _ in places) + ")"
    source = "counts inner join retained using (flock,bird)" if common else "counts"
    query = (
        """select flock,month,treatment,
        sum(case when phase='pre' then bouts else 0 end),
        sum(case when phase='removal' then bouts else 0 end),
        sum(case when phase='rejoin' then bouts else 0 end),
        count(*),count(distinct bird)
        from """
        + source
        + " "
        + where
        + """
        group by flock,month,treatment order by flock,
        case month when 'JULY' then 1 when 'NOVEMBER' then 2 else 3 end,treatment"""
    )
    out = []
    for g, m, t, a, b, cnt, n, who in c.execute(query, places or ()):
        assert n == 3 * who
        assert who == (len(places) if places else (3 if common else 4))
        out.append(
            {
                "flock": g,
                "month": m,
                "away": 1 if t == "first_ranked_removal" else 3,
                "counts": [a, b, cnt],
                "increase": b - a,
                "drop": b - cnt,
            }
        )
    assert len(out) == 11
    return out


def table(rows):
    def tally(sub):
        return {
            "n": len(sub),
            "up": sum(r["increase"] > 0 for r in sub),
            "flat": sum(r["increase"] == 0 for r in sub),
            "down": sum(r["increase"] < 0 for r in sub),
            "peak": sum(min(r["increase"], r["drop"]) > 0 for r in sub),
        }

    return {
        "top": tally([r for r in rows if r["away"] == 1]),
        "third": tally([r for r in rows if r["away"] == 3]),
        "right": sum((r["increase"] > 0) == (r["away"] == 1) for r in rows),
    }


def compare(rows):
    d = defaultdict(dict)
    for r in rows:
        d[r["flock"], r["month"]][r["away"]] = r
    pairs = [(v[1], v[3]) for v in d.values() if len(v) == 2]
    return [a["increase"] - b["increase"] for a, b in pairs]


def validate(rows, data):
    original = {}
    for x in data["calls"]["sessions"]:
        for k, label in [(1, "absent_first"), (3, "absent_third")]:
            original[x["group"], x["month"], k] = x[label]
    original["A", "NOVEMBER", 1] = data["calls"]["unpaired"]
    actual = {(r["flock"], r["month"], r["away"]): r["counts"] for r in rows}
    assert actual == original
    assert compare(rows) == data["calls"]["scores"]["primary"]["differences"]


def main():
    c = dataset()
    try:
        rows = session_totals(c)
        validate(rows, json.loads((HERE / "results.json").read_text()))
        print("common", table(rows))
        for r in rows:
            print(r)
        subs = {}
        for k in (1, 2, 3):
            for ids in combinations((2, 4, 5), k):
                v = session_totals(c, ids)
                name = "".join(map(str, ids))
                subs[name] = {**table(v), "paired_differences": compare(v)}
                print(name, subs[name])
        four = session_totals(c, common=False)
        print("four", table(four), compare(four))
        results = {
            "common": rows,
            "single_session": table(rows),
            "subsets": subs,
            "counting_all_four": table(four),
            "all_four_paired": compare(four),
            "all_four": four,
        }
        (HERE / "audit.json").write_text(json.dumps(results, indent=1, allow_nan=False) + "\n")
    finally:
        c.close()


if __name__ == "__main__":
    main()
