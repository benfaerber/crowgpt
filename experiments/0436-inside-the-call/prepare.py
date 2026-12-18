from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed

import call_center as cc
import numpy as np


def main():
    job = cc.Run("0436 Inside the call", ["choose", "features", "validate"])
    with job.stage("choose"):
        d = cc.nc.marks()
        by = defaultdict(list)
        idx = np.flatnonzero(cc.mask(d))
        for i in idx:
            by[d["stem"][i]].append(
                (i, d["start"][i], d["end"][i], d["mic"][i], d["quiet"][i], d["sha"][i])
            )
        jobs = [(stem, rows[i : i + 32]) for stem, rows in by.items() for i in range(0, len(rows), 32)]
    with job.stage("features") as st, ProcessPoolExecutor(4, initializer=cc.init) as pool:
        res = {}
        tasks = [pool.submit(cc.measure, *t) for t in jobs]
        for f in as_completed(tasks):
            for i, *z in f.result():
                res[i] = z
            st.update(len(res), len(idx))
    with job.stage("validate"):
        assert sorted(res) == idx.tolist()
        cc.OUT.mkdir(exist_ok=True, parents=True)
        fields = ("clip_ear", "clip_spec", "texture", "bg_texture")
        np.savez_compressed(
            cc.CACHE,
            index=idx,
            sha=d["sha"][idx],
            **{k: np.stack([res[i][j] for i in idx]) for j, k in enumerate(fields)},
        )
        data = cc.load()
        print("verified", len(idx), sum(data["kind"] == "selected"))


if __name__ == "__main__":
    main()
