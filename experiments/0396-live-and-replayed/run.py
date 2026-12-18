"""Measure pace in each recorded session and evaluate both planned contrasts."""

import json
from concurrent.futures import ProcessPoolExecutor, as_completed

import call_tables as c
import numpy as np
import phase_summary as p
import rhythm


def session(sid, path):
    with np.load(path, allow_pickle=False) as data:
        t, y, g = (data[k] for k in ("t", "side", "segment"))
        info = p.inventory(data)
        stats = rhythm.run(t, y, g, 39600000 + sid)
    return sid, info, stats


def run():
    from study_design import load

    progress = c.Run("0396 Pace in live and replayed calls", ["audit", "rotate", "evaluate"])
    with progress.stage("audit") as stage:
        design, listener, paths, audit = load()
        stage.update(1, 1)
    info, stats = {}, {}
    with progress.stage("rotate") as stage, ProcessPoolExecutor(4) as pool:
        jobs = [pool.submit(session, s, paths[s]) for s in sorted(design)]
        for i, job in enumerate(as_completed(jobs)):
            sid, inv, rows = job.result()
            stats[sid], info[sid] = rows, inv
            stage.update(i + 1, len(jobs))
    with progress.stage("evaluate") as stage:
        result = {"audit": audit, "draws": rhythm.DRAWS}
        for i, (key, minimum, guard) in enumerate(
            [("primary", 25, False), ("all", 0, False), ("guard", 25, True)]
        ):
            result[key] = p.analysis(design, stats, info, minimum, guard)
            stage.update(i + 1, 3)
        result["sessions"] = {
            s: {"condition": design[s][0], "bird_side": listener.get(s), **info[s], **p.row(stats[s])}
            for s in sorted(design)
        }
    return result


if __name__ == "__main__":
    output = run()
    (c.HERE / "results.json").write_text(json.dumps(output, indent=2, allow_nan=False) + "\n")
    for tag, z in output["primary"]["groups"].items():
        print(
            tag,
            z["included"],
            z["available"],
            z.get("gain"),
            z.get("rotation"),
            z.get("positive"),
            z.get("p"),
        )
        if "matched" in z:
            print(z["matched"]["all"])
