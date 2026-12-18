"""Post-score audit. Keep unreviewed times separate from adjudicated errors."""

from held import HERE, OUT, RAW, archive, held  # isort: skip

import json
from collections import Counter

import numpy as np
import soundfile as sf
from rooks import load


def interval_count(intervals):
    covered = 0
    last = 0
    for a, b in sorted(intervals):
        covered += max(0, b - max(last, a))
        last = max(last, b)
    return covered


def coverage(view, intervals):
    q = view["quality"] >= 0.5
    marked = np.char.find(view["issue"], "unreviewed") >= 0
    omitted = np.isin(view["stem"], list(intervals))
    assert not np.any(marked & ~omitted)
    out = {}
    for name, mask in [("all", q), ("without_unknown", q & ~marked), ("other_files", q & ~omitted)]:
        n = int(mask.sum())
        good = int((mask & view["right"]).sum())
        unknown = int((mask & marked).sum())
        mates = mask & view["called_mate"]
        out[name] = {
            "n": n,
            "matches": good,
            "unreviewed": unknown,
            "mate_guesses": int(mates.sum()),
            "mates_right": int((mates & view["right"]).sum()),
            "range": [good / n, (good + unknown) / n] if n else None,
        }
    return out


def clips():
    refs = archive(OUT / "group-key.npz")
    out = {}
    for year in ("2020", "2022"):
        x = archive(OUT / f"pred-{year}.npz")
        mask = np.char.startswith(refs["stem"], year)
        for key in ("stem", "start", "end"):
            np.testing.assert_array_equal(x[key], refs[key][mask])
        target = refs["names"][mask]
        z = x["mixed"]
        scores = np.sort(z, axis=1)[:, -2]
        k = (len(scores) + 3) // 4
        index = np.argsort(-scores, kind="stable")[:k]
        assert scores[index[-1]] > np.sort(scores)[-k - 1]
        right = {}
        for name in ("alone", "mixed"):
            best = np.argsort(x[name], axis=1)[:, -2:]
            right[name] = (np.sort(best, axis=1) == target).all(1)
        days = Counter(s[:8] for s in x["stem"][index])
        pairs = Counter(tuple(names) for names in target[index])
        out[year] = {
            "selected": k,
            "dates": len(days),
            "per_date": sorted(days.values()),
            "pairs": len(pairs),
            "per_pair": sorted(pairs.values()),
            "distinct_birds": len(np.unique(target[index])),
            "paired_hits": [int(right[key][index].sum()) for key in ("alone", "mixed")],
            "remaining": int(right["mixed"].sum() - right["mixed"][index].sum()),
        }
    return out


def run():
    events, _ = load()
    intervals = {}
    for stem in held():
        marks = events[int(stem[:4])][stem]
        skip = [(m.start, m.end) for m in marks if m.name == "Ignore"]
        if not skip:
            continue
        duration = sf.info(RAW / (stem + ".flac")).duration
        n = interval_count(skip)
        intervals[stem] = {"seconds": duration, "skipped_seconds": n / 1e6, "pieces": len(skip)}
    answers = archive(OUT / "screen-answers.npz")
    result = {
        "skip_files": list(intervals.values()),
        "scope": coverage(answers, intervals),
        "quarter": clips(),
    }
    main = json.loads((HERE / "results.json").read_text())
    assert result["scope"]["all"]["matches"] == main["exchanges"]["pooled"]["primary"]["both_right"]
    for year, row in result["quarter"].items():
        subset = main["overlap"][year]["subsets"]["top_quarter_mixed"]
        assert row["paired_hits"] == [subset[k]["hits"][2] for k in ("alone", "mixed")]
    return result


if __name__ == "__main__":
    result = run()
    (HERE / "audit.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(result)
