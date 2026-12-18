"""Score saved predictions once on the complement of the original calendar."""

from held import HERE, OUT, RAW, archive, dates, held, save  # isort: skip

import json

import numpy as np
import soundfile as sf
from assess import analyze
from confidence import OUT as SCREEN
from confidence import fit, inputs, join
from crowgpt.progress import Run
from groupcheck import evaluate as audit_groups
from identities import subset
from pair_score import evaluate as pair_eval
from pair_score import pool
from precision import evaluate, training
from rooks import load
from stream import roster


def apply(folder, development):
    raw = list(inputs(folder))
    selected = join([t for _, _, _, t in raw])
    assert not set(selected["date"]) & set(development["date"])
    quality = fit(development["features"], development["right"], selected["features"])
    selected["quality"] = quality
    save(folder / "screen.npz", selected)
    return raw


def test_changes(folder, stems, files, groups):
    development = archive(SCREEN / "candidates.npz")
    assert set(development["date"]) <= dates(roster())
    raw = apply(folder, development)
    pred = archive(folder / "screen.npz")
    view, refs = training(raw, files, groups, stems)
    for key in ("names", "indices", "date", "stem", "pairs"):
        np.testing.assert_array_equal(pred[key], view[key])
    assert set(refs) == dates(stems) and sum(refs.values())[0] == 255
    view["quality"] = pred["quality"]
    save(folder / "screen-answers.npz", view)
    result = evaluate(view, refs, seed=358)
    return result, audit_groups(folder, pred, files, groups)


def test_overlaps(folder, stems, groups):
    features = archive(folder / "group-features.npz")
    refs = archive(folder / "group-key.npz")
    assert "names" not in features
    for k in ("stem", "start", "end"):
        np.testing.assert_array_equal(features[k], refs[k])
    data = {**features, **refs}
    rng = np.random.default_rng(358)
    results, stats = {}, []
    for year in (2020, 2022):
        g = groups[year]
        part = subset(data, year)
        pred = archive(folder / f"pred-{year}.npz")
        baseline = archive(folder / f"baseline-{year}.npz")
        for k in ("stem", "start", "end"):
            np.testing.assert_array_equal(pred[k], part[k])
        pred["voice"] = baseline["voice"]
        row, s = pair_eval(g, part, pred, baseline["covered"], rng)
        row["days_without_clips"] = len(
            dates([t for t in stems if int(t[:4]) == year]) - set(part["date"])
        )
        stats.append(s)
        results[str(year)] = row
        print(year, row["means"], row["subsets"]["all"]["mixed"])
    results["pooled"] = pool(results, stats)
    print(results["pooled"])
    return results


def main():
    stems = held()
    run = Run("0358 Score new days only", ["changes", "overlap", "rank"])
    info = [sf.info(RAW / (stem + ".flac")) for stem in stems]
    result = {
        "files": len(stems),
        "dates": len(dates(stems)),
        "seconds": sum(i.duration for i in info),
        "channels": [i.channels for i in info],
    }
    files, groups = load()
    with run.stage("changes") as stage:
        result["exchanges"], result["group_errors"] = test_changes(OUT, stems, files, groups)
        stage.update(1, 1)
    with run.stage("overlap") as stage:
        result["overlap"] = test_overlaps(OUT, stems, groups)
        stage.update(1, 1)
    with run.stage("rank") as stage:
        analyze(OUT, stems, HERE / "continuous.json")
        stage.update(1, 1)
    (HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
