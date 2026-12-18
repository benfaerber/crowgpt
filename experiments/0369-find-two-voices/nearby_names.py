"""Secondary check of which names occur in overlapping annotations."""

from twotimes import HERE, YEARS, args  # isort: skip

import json
from collections import Counter, defaultdict

from choruses import participants
from held import archive
from pair_metrics import compare, propose, reference
from rooks import load


def annotation_sets(guess, events, g):
    marks = []
    for m in events:
        overlap = min(guess.end, m.end) - max(guess.start, m.start)
        if overlap <= 0 or 2 * overlap < min(guess.end - guess.start, m.end - m.start):
            continue
        names = (g.names.index(m.name),) if m.call else participants(g, m)
        if names:
            marks.append(set(names))
    return marks


def reason(marks, names):
    pair = set(names)
    if pair in marks:
        return "group_two"
    if any(pair <= v for v in marks):
        return "group_larger"
    if pair <= set().union(*[v for v in marks if len(v) == 1]):
        return "separate_singles"
    if pair <= set().union(*marks):
        return "several_marks"
    if pair & set().union(*marks):
        return "only_one"
    return "neither"


def summary(records):
    counts = Counter()
    pool = defaultdict(list)
    expected = 0
    for r, marks in records:
        pool[r.guess.stem].append(set(r.guess.names))
    matched = Counter()
    for r, marks in records:
        verdict = reason(marks, r.guess.names)
        counts[verdict] += 1
        if verdict not in ("neither", "only_one"):
            matched["supported"] += 1
            matched["same_group"] += int(verdict.startswith("group"))
        possible = set().union(*marks)
        shuffle = pool[r.guess.stem]
        expected += sum(p <= possible for p in shuffle) / len(shuffle)
    return {
        "total": len(records),
        "kinds": dict(counts),
        "supported": matched["supported"],
        "same_group": matched["same_group"],
        "within_file_expected": expected,
        "rows_alone_in_file": sum(len(s) == 1 for s in pool.values()),
    }


def audit(data, labels, groups, lengths, stems):
    parts = {}
    for y in YEARS:
        files = {s: labels[y][s] for s in stems if s.startswith(str(y))}
        duration = sum(lengths[k] for k in files)
        g = groups[y]
        ref = [t for s, ev in files.items() for t in reference(s, ev, g, lengths[s])]
        guesses = propose(g, data[y], "mixed", "mixed", duration)
        scores = compare(guesses, ref, files)
        parts[str(y)] = [
            (r, annotation_sets(r.guess, files[r.guess.stem], g)) for r in scores if r.guess.kept
        ]
    parts["pooled"] = [record for group in parts.values() for record in group]
    out = {}
    for k, items in parts.items():
        out[k] = {
            "all": summary(items),
            "no_time_match": summary([(r, m) for r, m in items if not r.matched]),
            "chorus_error": summary([(r, m) for r, m in items if r.error == "chorus"]),
            "wrong_names": summary([(r, m) for r, m in items if r.matched and r.right < 2]),
            "by_error": {
                key: summary([(r, m) for r, m in items if r.error == key])
                for key in sorted({r.error for r, _ in items if r.error})
            },
        }
    return out


if __name__ == "__main__":
    batch = args()
    data = {y: archive(batch.dest / f"blind-{y}.npz") for y in YEARS}
    out = audit(data, *load(), batch.lengths(), batch.stems)
    print(out["pooled"])
    name = "nearby" if batch.dev else "nearby_additional"
    (HERE / (name + ".json")).write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
