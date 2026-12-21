"""Use the field rendering, RecordingBuffer and CawDex head for every real bout."""

import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import check_teacher as field
from cawdex import head, single
from crowgpt.progress import Run
from crowgpt.region import SPECIES, Regions
from joint import BOUTS, FEATURES, HEAD, HERE, PILOT_FEATURES, PLACES, TYPES, digest


def pooled(span):
    return field.TEACHER.pool(field.embeddings(span))


def main():
    if FEATURES.exists():
        raise FileExistsError(FEATURES)
    run = Run("0630 CawDex field labels", ["index", "field audio", "labels"])
    with run.stage("index"):
        assert "torch" not in sys.modules
        index = BOUTS / "index.jsonl"
        rows = [json.loads(s) for s in index.read_text().splitlines() if s]
        ids = np.array([i for i, r in enumerate(rows) if r["species"] == SPECIES])
        spans = [(rows[i]["sample_offset"], rows[i]["n_samples"]) for i in ids]
        model = head()
        check = json.loads((HERE / "teacher_check.json").read_text())
        assert check["head_sha256"] == digest(HEAD)
    with run.stage("field audio") as stage:
        x = np.empty((len(ids), 1024))
        stage.update(0, len(ids))
        with ProcessPoolExecutor(max_workers=8, initializer=field.init) as pool:
            for n, vector in enumerate(pool.map(pooled, spans, chunksize=32), 1):
                x[n - 1] = vector
                if n % 64 == 0 or n == len(ids):
                    stage.update(n, len(ids))
                if n % 4096 == 0:
                    print(stage.run.state["field audio"]["note"], flush=True)
        assert n == len(ids) and np.isfinite(x).all()
    with run.stage("labels") as stage:
        scores = model.predict_proba(x)
        assert scores.shape == (len(ids), len(TYPES) - 1) and np.isfinite(scores).all()
        labels = single(scores)
        places = Regions.load(PLACES)
        use = np.array([places.assign(rows[i]["recording_id"]) == "California" for i in ids])
        with np.load(PILOT_FEATURES) as before:
            assert np.array_equal(ids, before["ids"])
            old = before["labels"]
            observed = field.compare(before["scores"], scores, old, labels, use)
        assert observed["batch_to_field"] == check["all"]["batch_to_field"]
        with FEATURES.with_suffix(".tmp").open("wb") as handle:
            np.savez(handle, ids=ids, x=x, scores=scores, labels=labels,
                     index_hash=digest(index), head_hash=digest(HEAD))
        FEATURES.with_suffix(".tmp").replace(FEATURES)
        stage.say(f"{len(ids)} bouts, {(old == labels).sum()} unchanged")
        print(dict(zip(*np.unique(labels, return_counts=True))), flush=True)


if __name__ == "__main__":
    main()
