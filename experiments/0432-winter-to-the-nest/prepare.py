import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
import season_audio as sa


def prepare(allow_partial=False):
    job = sa.nm.Run("0432 Winter and nest call features", ["labels", "measure", "verify"])
    with job.stage("labels"):
        files, groups, nests, match, bad, _ = sa.nm.read()
        jobs = sa.design(files, groups, nests, match, bad)
        absent = [s for s in jobs if not sa.nm.filename(s).is_file()]
        if absent and not allow_partial:
            raise FileNotFoundError(f"{len(absent)} recordings unavailable")
        tasks = []
        for stem, rows in sorted(jobs.items()):
            if stem in absent:
                continue
            bounds = sa.background_times(files, nests, stem)
            tasks.extend((stem, rows[i : i + 32], bounds) for i in range(0, len(rows), 32))
        total = sum(len(r) for _, r, _ in tasks)
        print(total, "calls,", len(absent), "missing recordings", flush=True)
    paths = [None] * len(tasks)
    with job.stage("measure") as st, ProcessPoolExecutor(4, initializer=sa.init) as pool:
        tasks_running = {pool.submit(sa.part, *t): i for i, t in enumerate(tasks)}
        done = 0
        for fut in as_completed(tasks_running):
            i = tasks_running[fut]
            paths[i] = fut.result()
            done += len(tasks[i][1])
            st.update(done, total)
    with job.stage("verify"):
        rows = []
        for path, (stem, samples, _) in zip(paths, tasks):
            r = sa.read_part(path)
            for k in ("row", "name", "stem", "start", "end", "kind", "margin", "shared", "disputed"):
                assert r[k].tolist() == [getattr(s, k) for s in samples]
            rows.append(r)
        data = {k: np.concatenate([r[k] for r in rows]) for k in rows[0]}
        original = sa.nm.voice.read()
        ids = {v: i for i, v in enumerate(original["sha"])}
        yes = data["kind"] == "winter"
        sel = [ids[v] for v in data["sha"][yes]]
        for field in ("ear", "spectrum", "background_spectrum", "length"):
            np.testing.assert_allclose(data[field][yes], original[field][sel], atol=2e-5, rtol=2e-5)
        assert not set(data["sha"][yes]) & set(data["sha"][~yes])
        print(int(yes.sum()), "verified winter references")
        if absent:
            return
        sa.write(sa.CACHE, data)
        sa.read()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--available", action="store_true", help="Fill local cache only when recordings are missing"
    )
    prepare(parser.parse_args().available)
