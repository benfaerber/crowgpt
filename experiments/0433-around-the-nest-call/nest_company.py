import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0432-winter-to-the-nest")]
import nest_marks as nm  # isort: skip

ro = nm.ro
Run = nm.Run


from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import product

import numpy as np

SECOND = ro.SECOND


def wording(m):
    return (m.event + " " + m.comment).lower()


def note(m):
    return any(k in wording(m) for k in ("bouin", "nest_call"))


def reply(a, b):
    return a is not None and b is not None and a.call and b.call and 0 <= b.start - a.end <= SECOND // 2


@dataclass(frozen=True)
class Trial:
    bird: tuple
    file: str
    kind: str
    recent: bool
    opening: bool
    partner: bool
    before: bool
    other: bool
    repeat: bool
    later: bool


def trials(events, stem, year, g, match, disagree):
    index = {name: k for k, name in enumerate(g.names)}
    for j, m in enumerate(events):
        if not m.call or (stem, j) in disagree:
            continue
        i = index[m.name]
        if g.sex[i] != "Female" or i not in g.partners:
            continue
        who = {g.names[k] for k in g.partners[i]}
        if (stem, j) in match:
            kind = "nest"
        elif note(m):
            kind = "extra"
        elif "beg" in wording(m):
            continue
        else:
            kind = "control"
        prev = events[j - 1] if j else None
        after = events[j + 1] if j + 1 < len(events) else None
        nxt = reply(m, after)
        # Restrict search by actual times, including simultaneous labels.
        recent = False
        opening = m.start >= 5 * SECOND
        later = False
        for k in range(j - 1, -1, -1):
            t = events[k]
            # The longest earlier annotations can be longer than ten seconds.
            if t.call:
                if t.name in who and m.start - 10 * SECOND <= t.start < m.start:
                    recent = True
                if t.name == m.name and m.start - t.end < 5 * SECOND:
                    opening = False
        for k in range(j + 1, len(events)):
            t = events[k]
            if t.start - m.end > 2 * SECOND:
                break
            if t.call and t.name in who and t.start >= m.end:
                later = True
        yield Trial(
            (year, i),
            stem,
            kind,
            recent,
            opening,
            nxt and after.name in who,
            reply(prev, m) and prev.name in who,
            nxt and after.name != m.name and after.name not in who,
            nxt and after.name == m.name,
            later,
        )


def contrast(rows, attribute="partner", recent=False, opening=False, extra=False):
    cells = defaultdict(lambda: [[], []])
    for r in rows:
        if (r.kind == "extra" and not extra) or (opening and not r.opening):
            continue
        key = (r.bird, r.file, r.recent if recent else None)
        cells[key][int(r.kind == "control")].append(getattr(r, attribute))
    by = defaultdict(list)
    for (bird, _, _), (a, b) in cells.items():
        if not a or not b:
            continue
        n, k = len(a), len(b)
        by[bird].append((n * k / (n + k), sum(a), n, sum(b), k))
    out = []
    for (year, i), table in sorted(by.items()):
        w, a, n, b, k = np.asarray(table).T
        case, control = float(np.average(a / n, weights=w)), float(np.average(b / k, weights=w))
        out.append(
            {
                "bird": i,
                "cohort": year,
                "strata": len(w),
                "fractions": [int(sum(x)) for x in [a, n, b, k]],
                "case": case,
                "control": control,
                "delta": case - control,
            }
        )
    if not out:
        return {"birds": 0}
    x = np.array([r["delta"] for r in out])
    signs = np.array(list(product([-1, 1], repeat=len(x))))
    return {
        "birds": len(out),
        "rows": out,
        "strata": sum(r["strata"] for r in out),
        "fractions": np.sum([r["fractions"] for r in out], axis=0).tolist(),
        "case": float(np.mean([r["case"] for r in out])),
        "control": float(np.mean([r["control"] for r in out])),
        "difference": float(x.mean()),
        "p": float(((signs @ x) >= x.sum() - 1e-10).mean()),
        "signs": len(signs),
        "positive": int((x > 1e-10).sum()),
    }


def network(files, groups, match):
    layers = {}
    for variant in ("original", "remove", "notes", "only_notes"):
        results = layers[variant] = {}
        for year in (2020, 2022):
            g = groups[year]

            def keep(stem, j, m, variant=variant):
                return not (
                    (variant in ("remove", "notes") and (stem, j) in match)
                    or (variant in ("notes", "only_notes") and note(m))
                )

            events = {
                stem: [m for j, m in enumerate(seq) if keep(stem, j, m)]
                for stem, seq in files[year].items()
            }
            counts = ro.by_day(g, events).sum(0)
            score = ro.features(counts)[0]
            links = sum(
                int(counts[1, i, j]) for i, others in g.partners.items() for j in others if j > i
            )
            best = score.copy()
            np.fill_diagonal(best, -np.inf)
            unique = (best == best.max(axis=1, keepdims=True)).sum(axis=1) == 1
            results[str(year)] = {
                "n": int(counts[0].trace()),
                "close": int(counts[1].sum() // 2),
                "mates": links,
                "rank": float(ro.score(g, score)),
                "first": int(sum(unique[i] and best[i].argmax() in g.partners[i] for i in g.partners)),
            }
    return layers


def contributions(events, g, match, stem):
    """Which pairs contributed the coincidences? No sorting or trimming by the result."""
    names = g.names
    times = defaultdict(list)
    for j, m in enumerate(events):
        if not m.call:
            continue
        i = names.index(m.name)
        for k in range(j + 1, len(events)):
            t = events[k]
            if t.start - m.start > SECOND:
                break
            if not t.call:
                continue
            other = names.index(t.name)
            if other not in g.partners.get(i, ()):
                continue
            times[tuple(sorted((i, other)))].append(
                (m.start, note(m) or note(t), (stem, j) in match or (stem, k) in match)
            )
    return [
        {
            "pair": list(pair),
            "n": len(rows),
            "first": min(r[0] for r in rows) / SECOND,
            "last": max(r[0] for r in rows) / SECOND,
            "note": sum(r[1] for r in rows),
            "subset": sum(r[2] for r in rows),
        }
        for pair, rows in sorted(times.items())
    ]


def analyse():
    files, groups, nests, match, bad, audit = nm.read()
    assert audit["multiple_candidates"] == 0 and len(bad) == 6
    entries = [
        r
        for year in (2020, 2022)
        for stem, seq in files[year].items()
        if stem in nests
        for r in trials(seq, stem, year, groups[year], match, bad)
    ]
    assert sum(r.kind == "nest" for r in entries) == 350
    result = {"counts": dict(Counter(r.kind for r in entries)), "network": network(files, groups, match)}
    (target,) = sorted(set(files[2022]) & set(nests))
    result["shared_B"] = contributions(files[2022][target], groups[2022], match, target)
    for cohort in ("both", 2020, 2022):
        selected = [r for r in entries if cohort == "both" or r.bird[0] == cohort]
        scores = result[str(cohort)] = {
            k: contrast(selected, k) for k in ("partner", "before", "repeat", "other", "later")
        }
        scores.update({k: contrast(selected, **{k: True}) for k in ("extra", "recent", "opening")})
        scores["expanded_recent"] = contrast(selected, extra=True, recent=True)
    s = result["both"]["partner"]
    result["passes"] = s["difference"] >= 0.05 and s["p"] <= 0.05
    return result
