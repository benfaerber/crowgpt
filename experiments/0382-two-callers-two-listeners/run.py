"""Report each of the few balanced comparisons."""

import json

import quartets as q


def evaluate():
    data, features = q.inputs()
    d = [r for r in data if r.certain]
    primary = q.crossed(d)
    labels = {v: f"E{i + 1}" for i, v in enumerate(sorted({v for k in primary for v in k}))}
    repeat = q.repeated(d)
    designs = {
        "complete": q.crossed(d, match=False, disjoint=False),
        "disjoint_days": q.crossed(d, match=False),
        "primary": primary,
        "one_context": q.crossed(d, same_context=True),
        "certain_context": q.crossed([z for z in d if z.known_context]),
        "all_callers": q.crossed(data),
        "paired_days": q.crossed(d, within_day=True),
    }
    matched = []
    for k, rows in primary.items():
        matched.append(
            {
                "roles": [labels[z] for z in k],
                "sets": len(rows),
                "contexts": [[r[0].context, r[2].context] for r in rows],
                "values": q.score(rows, features),
            }
        )
    twice = [
        {"context": key[1], "sets": len(sets), "values": q.repeat_scores(sets, features)}
        for key, sets in repeat.items()
    ]
    assert len(matched) == 5 and len(twice) == 4
    return {
        "sample": {
            "calls": len(d),
            "callers": len({v.caller for v in d}),
            "recipients": len({v.receiver for v in d}),
            "dates": len({v.date for v in d}),
            "links": len({(v.caller, v.receiver) for v in d}),
        },
        "design": {k: q.support(v) for k, v in designs.items()},
        "comparison": ["fraction_above_zero_with_half_for_ties", "mean_cosine"],
        "primary": q.summary([r["values"] for r in matched]),
        "details": matched,
        "within": {
            "without_context": len(q.repeated(d, False)),
            "with_context": len(repeat),
            "callers": len({z[0] for z in repeat}),
            "mean": q.summary([z["values"] for z in twice]),
            "details": twice,
        },
    }


if __name__ == "__main__":
    result = evaluate()
    (q.HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    for k, v in result.items():
        if k != "comparison":
            print(k, v)
