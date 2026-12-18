import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0380-which-listener"))
import listeners as w  # isort: skip

import hashlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from crowgpt.progress import Run
from measure import assemble, process

OUT = w.DATA / "experiments" / HERE.name
FEATURES = OUT / "features.npz"


def jobs(rows):
    names = "".join(f"{r.folder},{r.filename}\n" for r in rows)
    if (
        hashlib.sha256(names.encode()).hexdigest()
        != "ef097530f7412f7d31362e4bdd809240c2bff05cebdff134011975993d89be65"
    ):
        raise ValueError("Changed file selection")
    ledger = (OUT / "sha256.txt").read_text().splitlines()
    files = {name: sha for sha, name in (row.split("  ") for row in ledger)}
    assert len(ledger) == len(files) == len(set(files.values())) == len(rows)
    for r in rows:
        name = "audio/" + r.folder + "/" + r.filename
        yield r, OUT / name, files[name]


def main():
    run = Run("0381 Verify listener recordings", ["read", "measure"])
    with run.stage("read") as stage:
        t = w.setup(w.select(w.eligible(), 17))
        queue = list(jobs(t["files"]))
        stage.update(1, 1)
    with run.stage("measure") as stage:
        data = []
        with ProcessPoolExecutor(max_workers=4) as pool:
            for i, v in enumerate(pool.map(process, queue, chunksize=5)):
                data.append(v)
                if i % 20 == 0:
                    stage.update(i + 1, len(queue))
        a = assemble(data)
        np.testing.assert_array_equal(a["number"], [v.number for v in t["files"]])
        np.testing.assert_allclose(a["timing"][:, 0] * w.WINDOW, w.measurements(t))
        tmp = FEATURES.with_suffix(".partial.npz")
        np.savez_compressed(tmp, **a)
        tmp.replace(FEATURES)
        stage.update(len(queue), len(queue))
        print(
            len(data),
            "records",
            np.isfinite(a["before"][:, 0]).sum(),
            "with background",
            float(a["clipped"].max()),
            "clipping",
        )


if __name__ == "__main__":
    main()
