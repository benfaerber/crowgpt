"""Test four consecutive alternating calls against translated fixed rhythms."""

import json
from dataclasses import asdict, replace
from runpy import run_path

from alternation import HERE, SECOND, blocks, describe, placements, tails
from rooks import DATA, load


def reference():
    read = run_path(str(HERE.parent / "0342-other-flocks" / "run.py"))["read"]
    groups, _, files = read()
    one = {k: [replace(m, end=m.start + 1) for m in v] for k, v in files.items()}
    sample = blocks(one, groups["II"], "finch")
    dates = {"finch": sorted(one)}
    return {
        "all": describe(sample, dates),
        "day_one": describe([r for r in sample if r.file == "1"], {"finch": ["1"]}),
        "later": describe([r for r in sample if r.file != "1"], {"finch": sorted(set(one) - {"1"})}),
    }


def controls():
    a = [(0, 2), (6, 8)]
    w = placements(a, a, 24)
    assert 0 < w.p < 1
    n = 50
    # Balanced block count approximating the analytic independent placement distribution.
    return {
        "offset_example": asdict(w),
        "blocks": n,
        "independent_rounded": tails([w.p] * n, round(w.p * n)),
        "imposed_alternation": tails([w.p] * n, n),
    }


def main():
    files, groups = load()
    colonies = {2020: "A", 2022: "B"}
    dates = {c: sorted({k[:8] for k in files[y]}) for y, c in colonies.items()}

    def study(**kwargs):
        return [r for y, c in colonies.items() for r in blocks(files[y], groups[y], c, **kwargs)]

    primary = study()
    results = {"pooled": describe(primary, dates)}
    for c in colonies.values():
        results[c] = describe([r for r in primary if r.colony == c], {c: dates[c]})
    for value, key in [(True, "mate"), (False, "other")]:
        results[key] = describe([r for r in primary if r.mate == value], dates)
    for key, args in [
        ("half_block", {"phase": 2500000}),
        ("four_seconds", {"width": 4 * SECOND}),
        ("eight_seconds", {"width": 8 * SECOND}),
        ("gap_50ms", {"gap": 50000}),
    ]:
        results[key] = describe(study(**args), dates)
    notebook = {"20200123_090010", "20220202_115500"}
    assert notebook <= set(files[2020]) | set(files[2022])
    remaining_dates = {
        c: sorted({k[:8] for k in files[y] if k not in notebook}) for y, c in colonies.items()
    }
    results["without_examples"] = describe(
        [r for r in primary if r.file not in notebook], remaining_dates
    )
    extra = files[2021]
    results["returning"] = describe(
        blocks(extra, colony="other_year"), {"other_year": sorted({k[:8] for k in extra})}
    )
    for group, r in results.items():
        if r["blocks"]:
            print(
                group,
                r["blocks"],
                r["informative"],
                r["observed"],
                *[round(r[k]["expected"], 2) for k in ("order_only", "allow_overlap", "rhythms")],
                r["date_interval"],
                r["rhythms"]["p_high"],
                r["rhythms"]["p_low"],
            )
        else:
            print(group, "empty")
    p = results["pooled"]
    results["clears_plan"] = bool(
        p.get("informative", 0) >= 20
        and p["informative_dates"] >= 6
        and p["rhythms"]["p_high"] <= 0.01
        and p["date_interval"][0] > 0
        and min(results[k].get("excess", 0) for k in ("A", "B")) > 0
    )
    results["finch"] = reference()
    results["controls"] = controls()
    print("finch", results["finch"]["all"])
    path = DATA / "experiments" / HERE.name
    path.mkdir(exist_ok=True, parents=True)
    (path / "blocks.json").write_text(json.dumps([asdict(r) for r in primary], indent=2) + "\n")
    (HERE / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
