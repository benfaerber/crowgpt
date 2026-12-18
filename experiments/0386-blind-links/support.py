import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0385-voices-in-time")]
from scenes import DATA, STEP, YEARS, np  # isort: skip

from assignments import assign
from candidates import archive, calibrate, ordered_pair, proposals, read_single
from crowgpt.progress import Run
from held import save
from moments import read_track
from rooks import load
from twotimes import args, select

OUT = DATA / "experiments" / HERE.name
VARIANTS = ("direct", "plus")
MARGIN = 100000


def window_max(track, start, end):
    if end < start:
        raise ValueError("Nonpositive duration")
    a = max(0, (int(start) - MARGIN + STEP // 2 - 1) // STEP)
    b = min(len(track), (int(end) + MARGIN + STEP // 2) // STEP)
    if a >= b:
        raise ValueError("Outside track")
    return track[a:b].max(0)


def pool(batch, method, solo, duo):
    def empty(r):
        return np.full((len(r["stem"]), solo["voice"].shape[1]), np.nan, dtype="f")

    a, b = empty(solo), empty(duo)
    for stem in np.union1d(solo["stem"], duo["stem"]):
        tracks = read_track(batch, method, stem)
        for target, source, joined in [(a, solo, False), (b, duo, True)]:
            for i in np.flatnonzero(source["stem"] == stem):
                start = source["start"][i]
                target[i] = window_max(tracks, start, source["end"][i] if joined else start)
    assert np.isfinite(a).all() and np.isfinite(b).all()
    return a, b


def rival(s, i, bird):
    p = s[i, bird]
    high = s[i].max(1)
    return np.column_stack(
        [p, high, high - p, (s[i] > p[:, None]).sum(1), s[i].sum(1), p / s[i].sum(1).clip(1e-10)]
    )


def features(table, branch, pairs, one, two):
    ids, x, y = [table[k] for k in ("event", "first", "second")]
    if branch == "single":
        return rival(one, ids, x)
    if branch == "change":
        i, j = pairs[:2, ids].astype(int)
        a = ordered_pair(rival(one, i, x), rival(one, j, y))
        b = ordered_pair(rival(one, i, y), rival(one, j, x))
        return np.column_stack(
            [
                a,
                b,
                one[i, x] * one[j, y],
                one[i, y] * one[j, x],
                (one[i] * one[j]).sum(1),
                np.abs(one[i] - one[j]).sum(1),
            ]
        )
    if branch == "overlap":
        a = ordered_pair(rival(two, ids, x), rival(two, ids, y))
        return np.column_stack([a, two[ids, x] * two[ids, y], two[ids, x] + two[ids, y]])
    raise ValueError(branch)


def tables(batch, y):
    base = proposals(batch, y)
    solo = read_single(batch, y)
    duo = archive(batch.dest / f"blind-{y}.npz")
    d = {}
    for method, key in zip(("random", "natural"), VARIANTS, strict=True):
        one, two = pool(batch, method, solo, duo)
        target = {}
        for k, table in base.items():
            z = features(table, k, solo["pairs"], one, two)
            target[k] = {**table, "features": np.column_stack([table["features"], z])}
        d[key] = target
        base = target
    return d


def model_folder(batch, variant):
    return OUT / batch.dest.name / variant


def main():
    batch = args()
    train = select()
    files, groups = load()
    run = Run("0386 Combine voice tracks " + batch.dest.name, ["features", "calibration"])
    examples, marks, tests = {}, {}, {}
    with run.stage("features") as stage:
        for i, y in enumerate(YEARS):
            examples[y] = tables(train, y)
            marks[y] = assign(train, y, examples[y]["direct"], files[y], groups[y].names)
            tests[y] = examples[y] if batch.dev else tables(batch, y)
            stage.update(i + 1, len(YEARS))
    with run.stage("calibration") as stage:
        done = 0
        for y, other in zip(YEARS, reversed(YEARS), strict=True):
            assert not set(groups[y].names) & set(groups[other].names)
            for key in VARIANTS:
                where = model_folder(batch, key)
                where.mkdir(exist_ok=True, parents=True)
                for k, test in tests[y][key].items():
                    votes = calibrate(examples[other][key][k], marks[other][k], test)
                    save(where / f"{k}-{y}.npz", votes)
                    done += 1
                    stage.update(done, 12)


if __name__ == "__main__":
    main()
