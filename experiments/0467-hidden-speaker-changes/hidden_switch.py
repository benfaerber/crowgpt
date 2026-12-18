"""What a timing rule keeps and drops in two annotations of the very same sound."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0466-next-few-calls")]
import quick_group as qg  # isort: skip

nm = qg.un.wa.nm
ro = nm.ro
from collections import Counter
from itertools import pairwise

import numpy as np


def status(g, initial, m):
    if m.name in ro.UNKNOWN:
        return {"Pls": "multiple", "Inc": "unknown", "Ignore": "skip"}[m.name]
    if getattr(m, "song", False):
        return "song"
    if initial == m.name:
        return "repeat"
    if g.names.index(m.name) in g.partners.get(g.names.index(initial), ()):
        return "partner"
    return "other"


def windows(seq, positions, g, named=False):
    ix = [j for j, m in enumerate(seq) if not named or m.call]
    keyed = {v: i for i, v in enumerate(ix)}
    t = np.array([seq[i].start for i in ix])
    file = np.zeros(len(t), int)
    out = {}
    for a in positions:
        w = qg.window(keyed[a], file, t, 5, 2 * ro.SECOND)
        z = [ix[k] for k in w]
        assert z[0] == a
        out[a] = (z, [status(g, seq[a].name, seq[k]) for k in z[1:]])
    return out


def fixed(labels, starts, last, broad, mapping):
    # The selected labels here agree at each endpoint and every intermediate selected call.
    if not labels or any(x != "repeat" for x in labels):
        return None
    keep = mapping[starts : last + 1]
    if not all(ok for pos, ok in keep):
        return None
    picked = {k for k, ok in keep}
    return [broad[k] for k in range(keep[0][0] + 1, keep[-1][0]) if k not in picked]


def tally(rows):
    cnt = Counter(z for q in rows for z in q)
    named = sum(cnt[k] for k in ("repeat", "partner", "other"))
    return {
        "anchors": len(rows),
        "with_more": sum(bool(q) for q in rows),
        "switch": sum(bool({"partner", "other"} & set(q)) for q in rows),
        "partner": sum("partner" in q for q in rows),
        "ambiguous": sum(bool({"unknown", "multiple", "skip", "song"} & set(q)) for q in rows),
        "repeat_only": sum(bool(q) and set(q) == {"repeat"} for q in rows),
        "purity": cnt["repeat"] / named if named else None,
        "extra": dict(sorted(cnt.items())),
        "next": dict(sorted(Counter(q[0] for q in rows if q).items())),
    }


def summarize(rows):
    out = {
        k: tally([q[k] for q in rows if q[k] is not None])
        for k in ("selected", "broad", "named", "between", "disjoint")
    }
    used = [q for q in rows if q["between"] is not None]
    out["both_more"] = sum(bool(q["selected"]) and bool(q["broad"]) for q in rows)
    out["span_ms"] = (
        (np.quantile([q["span"] for q in used], [0, 0.5, 1]) / 1000).tolist() if used else []
    )
    return out


def same(files, groups, nests, match, disagree):
    inv = {(s, i): (k, (s, k) not in disagree) for (s, k), i in match.items()}
    rows = []
    for file, s in enumerate(sorted({k for k, i in match})):
        year = int(s[:4])
        g = groups[year]
        seq = nests[s]
        events = files[year][s]
        m = [inv[s, i] for i in range(len(seq))]
        assert all(x[0] < y[0] for x, y in pairwise(m))
        ids = [i for i, (k, ok) in enumerate(m) if ok]
        pos = [m[i][0] for i in ids]
        picked = windows(seq, ids, g)
        broad = windows(events, pos, g)
        named = windows(events, pos, g, True)
        limit = -1
        for i in ids:
            k = m[i][0]
            assert events[k].name == seq[i].name
            ix, x = picked[i]
            v = {r: status(g, seq[i].name, events[r]) for r in range(k + 1, m[ix[-1]][0])}
            between = fixed(x, i, ix[-1], v, m)
            chosen = between is not None and i > limit
            if chosen:
                limit = ix[-1]
            example = None
            if chosen and ({"partner", "other"} & set(between)):
                example = {
                    "file": file,
                    "start_row": i,
                    "n": len(ix),
                    "events": [
                        [
                            round((events[j].start - events[k].start) / 1000, 3),
                            round((events[j].end - events[k].start) / 1000, 3),
                            status(g, seq[i].name, events[j]),
                            (s, j) in match,
                        ]
                        for j in range(k, m[ix[-1]][0] + 1)
                    ],
                }
            rows.append(
                {
                    "example": example,
                    "year": year,
                    "file": file,
                    "bird": (year, g.names.index(seq[i].name)),
                    "selected": x,
                    "broad": broad[k][1],
                    "named": named[k][1],
                    "between": between,
                    "span": seq[ix[-1]].start - seq[i].start,
                    "disjoint": between if chosen else None,
                }
            )
    assert len(rows) == 350 and len({q["bird"] for q in rows}) == 8
    return rows


def archive(files, groups, year):
    both = {}
    for named in (False, True):
        rows = []
        for events in files[year].values():
            eligible = [j for j, m in enumerate(events) if m.call]
            rows.extend(x for _, x in windows(events, eligible, groups[year], named).values())
        both["named" if named else "broad"] = tally(rows)
    return both


def main():
    files, groups, nests, match, disagree, _ = nm.read()
    rows = same(files, groups, nests, match, disagree)
    result = {
        "pooled": summarize(rows),
        "examples": [q["example"] for q in rows if q["example"] is not None],
    }
    for key in ("year", "file", "bird"):
        result[key] = [
            summarize([q for q in rows if q[key] == k]) for k in sorted({q[key] for q in rows})
        ]
    result["archive"] = [archive(files, groups, y) for y in (2020, 2022)]
    assert sum(r["named"]["anchors"] for r in result["archive"]) == 10621
    return result
