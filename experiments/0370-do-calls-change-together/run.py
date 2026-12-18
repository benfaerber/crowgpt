"""Frozen measurement comparisons, with no model fitting."""

from colour import HERE, args, cache  # isort: skip

import json

from parallel_change import analyze, exchanges
from rooks import load


def main():
    key, stems, _ = args()
    data = cache(key)
    _, groups = load()
    dates = {y: sorted({s[:8] for s in stems if s.startswith(y)}) for y in ("2020", "2022")}
    pairs = exchanges(data, groups)
    results = {"main": analyze(data, pairs, dates, tests=True)}
    for mode in ("unique", "mic", "position", "local", "distant"):
        results[mode] = analyze(data, pairs, dates, mode)
    for key2, options in [
        ("gap150", {"floor": 150000}),
        ("slower", {"slow": True}),
        ("repeat", {"repeat": True}),
    ]:
        results[key2] = analyze(data, exchanges(data, groups, **options), dates)
    for k, mate in [("mates", True), ("other", False)]:
        results[k] = analyze(data, [r for r in pairs if r.mate == mate], dates)
    print(results["main"])
    for k, r in results.items():
        print(
            k,
            r["duration"]["exchanges"],
            *[round(a["score"], 4) if a["score"] is not None else None for a in r.values()],
        )
    if key == "additional":
        original = json.loads((HERE / "results.json").read_text())["main"]
        for feature in ("duration", "fine"):
            before, after = original[feature], results["main"][feature]
            after["supported"] = bool(
                before["meets_development"]
                and after["score"] is not None
                and all((z - 0.5) * (before["score"] - 0.5) > 0 for z in after["date_interval"])
            )
    name = "results" if key == "original" else key
    (HERE / (name + ".json")).write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
