"""First 30 seconds of each file in the fixed 0111 seasonal draw."""

import json
import os
import pickle
import sqlite3
import subprocess
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from reviewed import DATA, LENGTH, OUT, SR, B, Run, file_path, represent, strongest


def sample():
    path = OUT.parent / "0111-begging-false-alarms/seasonal.json"
    ids = sorted(map(int, json.loads(path.read_text())))
    db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
    g = []
    for i in ids:
        d, f, slug, src = db.execute(
            "select date,file_path,slug,source from recordings where id=?", (i,)
        ).fetchone()
        m = d[5:7]
        assert m in ("11", "12", "01", "02", "06", "07") and src not in (
            "macaulay",
            "xeno_canto",
        )
        if slug == "american-crow":
            g.append({"id": i, "path": str(file_path(f)), "summer": m in ("06", "07")})
    db.close()
    return g


def extract(r):
    z = subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-threads",
            "1",
            "-i",
            r["path"],
            "-vn",
            "-t",
            "30",
            "-ar",
            str(SR),
            "-ac",
            "1",
            "-f",
            "f32le",
            "pipe:1",
        ],
        check=True,
        capture_output=True,
        timeout=90,
    )
    y = np.frombuffer(z.stdout, dtype="<f4")
    pos = strongest(y)
    if pos is None:
        return
    j, level = pos
    return r | {"x": represent(y[j : j + LENGTH]), "level": level}


def read():
    return pickle.loads((OUT / "seasonal.pkl").read_bytes())


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    os.environ.setdefault("MPLCONFIGDIR", str(OUT / "mpl"))
    g = sample()
    print(len(g), flush=True)
    out = []
    with (
        Run("0242 seasons", ["loud"]).stage("loud") as stage,
        ProcessPoolExecutor(4, initializer=B.init) as pool,
    ):
        for i, r in enumerate(pool.map(extract, g), 1):
            if r:
                out.append(r)
            if i % 20 == 0 or i == len(g):
                stage.update(i, len(g))
    print(len(out))
    (OUT / "seasonal.pkl").write_bytes(pickle.dumps(out, protocol=5))


if __name__ == "__main__":
    main()
