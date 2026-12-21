"""Diagnostic of the time index using all annotated seconds."""

import os
import pickle
from concurrent.futures import ProcessPoolExecutor, as_completed

from decode_check import (
    OUT,
    SHIFTS,
    B,
    Run,
    cached,
    data,
    file_path,
    represent,
    sequential,
)

# isort: split
from marked import by


def more(job):
    group, existing = job
    times = {r["start"] + s for r in group for s in SHIFTS if r["start"] + s >= 0}
    need = times - set(existing)
    key = group[0]["id"]
    target = OUT / "parts" / f"{key}.pkl"
    if target.exists():
        expected, saved = pickle.loads(target.read_bytes())
        if expected == need:
            return key, saved
    q = sequential(file_path(group[0]["path"]), need)
    out = {t: {"x": represent(z["p"]), "level": z["level"]} for t, z in q.items()}
    tmp = target.with_suffix(".new")
    tmp.write_bytes(pickle.dumps((need, out), protocol=5))
    tmp.replace(target)
    return key, out


def read():
    return pickle.loads((OUT / "near.pkl").read_bytes())


def main():
    old = cached()
    (OUT / "parts").mkdir(exist_ok=True)
    g, _ = data()
    todo = [(h, list(old[k][0])) for k, h in by(g, "id").items()]
    todo.sort(key=lambda job: -max(r["start"] for r in job[0]))
    os.environ.setdefault("MPLCONFIGDIR", str(OUT / "mpl"))
    result = {}
    with (
        Run("0247 neighboring seconds", ["encode"]).stage("encode") as stage,
        ProcessPoolExecutor(5, initializer=B.init) as pool,
    ):
        for i, f in enumerate(as_completed([pool.submit(more, v) for v in todo]), 1):
            key, res = f.result()
            result[key] = res
            if i % 15 == 0 or i == len(todo):
                stage.update(i, len(todo))
    path = OUT / "near.pkl"
    tmp = path.with_suffix(".new")
    tmp.write_bytes(pickle.dumps(result, protocol=5))
    tmp.replace(path)


if __name__ == "__main__":
    main()
