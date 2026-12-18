"""Score each direction from times alone before checking the side key."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0396-live-and-replayed")]
import call_tables as c  # isort: skip
import study_design as sd  # isort: skip
import listening  # isort: skip
import reply_summary as r  # isort: skip

import json

import numpy as np

SPECS = {"main": {}, "brief": {"quiet": 1}, "long": {"quiet": 4}, "late_reply": {"lo": 0.2, "hi": 1}}


def run():
    progress = c.Run("0397 Timing tests for listener direction", ["measure", "contrast"])
    design, listener, paths, audit = sd.load()
    data = {k: {} for k in SPECS}
    counts = {}
    with progress.stage("measure") as stage:
        for i, (sid, path) in enumerate(paths.items()):
            with np.load(path, allow_pickle=False) as f:
                t, y, g = (f[k] for k in ("t", "side", "segment"))
                counts[sid] = np.bincount(y, minlength=2).tolist()
                for key, kwargs in SPECS.items():
                    data[key][sid] = listening.compare(t, y, g, **kwargs)
            stage.update(i + 1, len(paths))
    with progress.stage("contrast") as stage:
        result = {"audit": audit}
        for i, (key, values) in enumerate(data.items()):
            result[key] = r.scores(design, values, listener, counts, 25)
            stage.update(i + 1, len(data) + 1)
        result["all"] = r.scores(design, data["main"], listener, counts, 1)
        result["sessions"] = {
            s: {
                "condition": design[s][0],
                "bird_side": listener.get(s),
                "counts": counts[s],
                "receivers": data["main"][s],
            }
            for s in sorted(design)
        }
        stage.update(len(data) + 1, len(data) + 1)
    return result


if __name__ == "__main__":
    output = run()
    (HERE / "results.json").write_text(json.dumps(output, indent=2, allow_nan=False) + "\n")
    for tag, z in output["main"]["groups"].items():
        print(tag, z["n"], z.get("mean_min"), z.get("above_five"), z.get("subjects", {}).get("adjusted"))
        if "matched" in z:
            print(z["matched"]["all"])
