"""Apply exactly the same frame contrast to the already reviewed patches."""

import hashlib
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import soundfile as sf
import soxr
from development import HERE, OUT, Run, by
from spectrum import SR, WINDOW, fixed

sys.path.insert(0, str(HERE.parent / "0242-sound-beyond-level"))
from reviewed import data, file_path
from voice_transfer import unit


def process(frags, measure=fixed):
    z = {}
    with sf.SoundFile(file_path(frags[0]["path"])) as f:
        rate = f.samplerate
        for r in sorted(frags, key=lambda x: x["start"]):
            start = rate * r["start"]
            a = max(0, start - rate)
            f.seek(a)
            x = f.read(start - a + rate, dtype="float32", always_2d=True).mean(1)[
                start - a :
            ]
            y = soxr.resample(x, rate, SR)
            j = r["pos"]
            patch = y[j : j + WINDOW]
            assert hashlib.sha256(patch.tobytes()).hexdigest() == r["sha"]
            z[r["id"], r["start"], r["sha"]] = measure(patch)
    return z


def archive():
    assert (HERE / "LOCK.md").is_file()
    OUT.mkdir(exist_ok=True, parents=True)
    g, _ = data()
    dest = OUT / "sections.pkl"
    if not dest.exists():
        bank = {}
        jobs = list(by(g, "id").values())
        with (
            Run("0254 Checking the acoustic labels", ["sections"]).stage(
                "sections"
            ) as stage,
            ProcessPoolExecutor(4) as pool,
        ):
            for j, v in enumerate(pool.map(process, jobs, chunksize=3), 1):
                bank.update(v)
                if j % 30 == 0 or j == len(jobs):
                    stage.update(j, len(jobs))
        dest.write_bytes(pickle.dumps(bank, protocol=5))
    h = pickle.loads(dest.read_bytes())
    assert len(h) == len(g)
    z = [
        r
        | h[r["id"], r["start"], r["sha"]]
        | {"db": r["level"], "fold": int(r["rec"], 16) % 5}
        for r in g
    ]
    for i, a in by(z, "fold").items():
        train = [r for r in z if r["fold"] != i]
        x = np.stack([r["x"] for r in a])
        for label, key in [("crow", "generic"), ("beg", "reviewed")]:
            m = unit(train, "x", label)
            for r, q in zip(a, m.decision_function(x), strict=True):
                r[key] = q
    return z


if __name__ == "__main__":
    print(len(archive()))
