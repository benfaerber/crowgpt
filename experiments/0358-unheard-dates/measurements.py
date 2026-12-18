"""Fixed-width descriptors for detected sounds and the separate two-name test."""

from held import OUT, RAW, held, save  # isort: skip

from concurrent.futures import ProcessPoolExecutor, as_completed

import describe
import numpy as np
import soundfile as sf
from crowgpt.progress import Run
from double import selected
from identities import fit_names, scores, subset
from rooks import SECOND, load
from voice import group_data, read
from wavebank import prepare, store


class Four:
    """Limit only the event descriptors to the width used in development."""

    def __init__(self, tape):
        self.tape = tape

    def read(self, n, **kwargs):
        return self.tape.read(n, **kwargs)[:, :4]

    def seek(self, a):
        return self.tape.seek(a)


def features(raw, stem, rows, with_sound):
    with sf.SoundFile(raw / (stem + ".flac")) as tape:
        source = Four(tape)
        body = [describe.measure(source, stem, *row) for row in rows]
        out = {k: np.stack([v[k] for v in body]) for k in body[0]}
        waves = []
        if with_sound:
            for v in body:
                x = describe.clip(source, v["start"], v["end"])
                waves.append(prepare(x[:, v["mic"]]))
    return out, waves


def measure(stems, spans, folder, with_sound, stage):
    jobs = [(s, spans[s][j : j + 64]) for s in stems for j in range(0, len(spans[s]), 64)]
    parts = {}
    total = sum(len(v) for v in spans.values())
    count = 0
    with ProcessPoolExecutor(4, initializer=describe.init) as pool:
        pending = {
            pool.submit(features, folder, s, rows, with_sound): j for j, (s, rows) in enumerate(jobs)
        }
        for task in as_completed(pending):
            j = pending[task]
            data, waves = task.result()
            stem, rows = jobs[j]
            np.testing.assert_array_equal(data["start"], rows[:, 0])
            np.testing.assert_array_equal(data["end"], rows[:, 1])
            assert np.all(data["stem"] == stem)
            parts[j] = data, waves
            count += len(rows)
            stage.update(count, total)
    assert count == total
    result = {k: np.concatenate([parts[i][0][k] for i in range(len(parts))]) for k in parts[0][0]}
    sounds = [w for i in range(len(parts)) for w in parts[i][1]]
    return result, sounds


def group_spans(stems, raw, files, groups):
    intervals = {}
    labels = []
    for s in stems:
        y = int(s[:4])
        length = round(sf.info(raw / (s + ".flac")).duration * SECOND)
        events = list(selected(s, files[y][s], groups[y], length))
        intervals[s] = np.array([(v.start, v.end, 1.0) for v in events], float).reshape(-1, 3)
        labels.extend(events)
    refs = {
        k: np.array([getattr(v, k) for v in labels]) for k in ("start", "end", "names", "margin", "stem")
    }
    return intervals, refs


def logit(train, part, g, year):
    source, y = group_data(train, g, year)
    assert not np.intersect1d(source["date"], part["date"]).size
    p = fit_names(source, y, part, g.size, ("ear", "spectrum"), 0.05)
    available = np.isin(np.arange(g.size), y[source["margin"] >= 50000])
    return p, np.tile(available, (len(p), 1))


def main():
    stems = held()
    files, groups = load()
    run = Run("0358 Measure voices from additional recordings", ["proposals", "groups", "baseline"])
    with run.stage("proposals") as stage:
        spans = {s: np.load(OUT / "proposals" / (s + ".npy"), allow_pickle=False) for s in stems}
        data, _ = measure(stems, spans, RAW, False, stage)
        save(OUT / "detections.npz", data)
    with run.stage("groups") as stage:
        spans, refs = group_spans(stems, RAW, files, groups)
        data, waves = measure(stems, spans, RAW, True, stage)
        for key in ("stem", "start", "end"):
            np.testing.assert_array_equal(data[key], refs[key])
        save(OUT / "group-key.npz", refs)
        data["date"] = np.array([s[:8] for s in data["stem"]])
        data["year"] = np.array([int(s[:4]) for s in data["stem"]])
        save(OUT / "group-features.npz", data)
        store(OUT / "group-waves.npz", waves)
    with run.stage("baseline") as stage:
        enrol = read()
        for j, year in enumerate((2020, 2022)):
            part = subset(data, year)
            p, covered = logit(enrol, part, groups[year], year)
            save(OUT / f"baseline-{year}.npz", {"voice": p, "covered": covered})
            stage.update(j + 1, 2)
    scores(OUT, stems, groups)


if __name__ == "__main__":
    main()
