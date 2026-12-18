"""Apply the original acoustic contrast to additional days, without refitting to them."""

from projection import HERE, analyze, annotate, sources  # isort: skip

import json
from concurrent.futures import ProcessPoolExecutor, as_completed

import extract
import numpy as np
import soundfile as sf
from correlate import compare
from crowgpt.progress import Run
from held import RAW, archive, held, save
from marks import read, strata
from measurements import Four
from rooks import DATA, SECOND, load

OUT = DATA / "experiments" / HERE.name


def jobs():
    files, _ = load()
    for s in held():
        path = RAW / (s + ".flac")
        marks = files[int(s[:4])][s]
        rows = [
            (j, marks[j], m, q)
            for j, m, q in extract.eligible(marks, round(sf.info(path).duration * SECOND))
        ]
        for k in range(0, len(rows), 40):
            yield path, rows[k : k + 40]


def measure(path, rows):
    with sf.SoundFile(path) as tape:
        return [extract.describe(Four(tape), path.stem, item) for item in rows]


def voices(stage):
    path = OUT / "voices.npz"
    if not path.exists():
        tasks = list(jobs())
        parts = {}
        with ProcessPoolExecutor(4, initializer=extract.init) as pool:
            pending = {pool.submit(measure, *args): j for j, args in enumerate(tasks)}
            for i, future in enumerate(as_completed(pending)):
                parts[pending[future]] = future.result()
                stage.update(i + 1, len(tasks))
        rows = [r for k in range(len(parts)) for r in parts[k]]
        data = {k: np.stack([r[k] for r in rows]) for k in rows[0]}
        save(path, data)
    raw = archive(path)
    raw["mic_level"] = np.column_stack([raw["db"], np.eye(4)[raw["mic"]], raw["channels"]])
    return raw


def main():
    OUT.mkdir(exist_ok=True)
    data, groups, values = read(True)
    train, codes = sources()
    assert not set(train["date"]) & set(data["date"])
    if len({r.name for r in strata(data, values)}) < 5:
        raise ValueError("Fewer than five test birds with both marks")
    run = Run("0366 Context on additional dates", ["features", "randomization"])
    with run.stage("features") as stage:
        new = voices(stage)
        for k in ("start", "end", "row", "name", "stem"):
            np.testing.assert_array_equal(data[k], new[k])
        test = annotate({**data, **new})
    with run.stage("randomization") as stage:
        result = analyze(train, codes, test, values, stage.update)
        result["delay_follow_up"] = compare(data, groups, values)
    (HERE / "additional.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
