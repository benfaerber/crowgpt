"""Score both the full ranking and the fixed number of nominations per hour."""

from twotimes import HERE, YEARS, args  # isort: skip

import json

from held import archive
from pair_metrics import combine, compare, propose, reference
from rooks import SECOND, load

METHODS = {
    "mixed": ("mixed", "mixed"),
    "detection_only": ("detection", "mixed"),
    "alone": ("alone", "alone"),
    "alone_same_times": ("mixed", "alone"),
}


def analysis(batch):
    labels, groups = load()
    lengths = batch.lengths()
    pools = {k: [] for k in METHODS}
    result = {"hours": sum(lengths.values()) / (SECOND * 3600)}
    for y in YEARS:
        group = groups[y]
        files = {s: labels[y][s] for s in batch.stems if s.startswith(str(y))}
        original = archive(batch.dest / f"blind-{y}.npz")
        duration = sum(lengths[s] for s in files)
        assert set(original["stem"]) <= set(files)
        assert 0 <= len(original["start"]) == len(original["peak"])
        dates = sorted({s[:8] for s in files})
        ref = [v for s, m in files.items() for v in reference(s, m, group, lengths[s])]
        row = {"hours": duration / (SECOND * 3600)}
        result[str(y)] = row
        for key, (rank, voice) in METHODS.items():
            events = propose(group, original, rank, voice, duration)
            scored = compare(events, ref, files)
            pools[key].append((ref, scored, dates))
            row[key] = combine([(ref, scored, dates)])
        assert row["mixed"]["all"]["time_match"] == row["alone_same_times"]["all"]["time_match"]
        assert (
            row["mixed"]["retained"]["time_match"] == row["alone_same_times"]["retained"]["time_match"]
        )
    result["pooled"] = {k: combine(p) for k, p in pools.items()}
    pooled = result["pooled"]["mixed"]["retained"]
    if batch.dev:
        assert pooled["protected_ref"] == 383
    else:
        controls = archive(batch.previous / "pred-2020.npz"), archive(batch.previous / "pred-2022.npz")
        assert pooled["protected_ref"] == sum(len(d["start"]) for d in controls)
    result["meets_numbers"] = bool(
        pooled["n"]
        and pooled["precision"] >= 0.25
        and pooled["recall"] >= 0.05
        and all(result[str(y)]["mixed"]["retained"]["both_right"] > 0 for y in YEARS)
    )
    return result


if __name__ == "__main__":
    batch = args()
    out = analysis(batch)
    for key in ("2020", "2022", "pooled"):
        print(key, out[key]["mixed"]["retained"])
    print("All proposals", out["pooled"]["mixed"]["all"])
    path = HERE / ("results.json" if batch.dev else "additional.json")
    path.write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
