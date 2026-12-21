"""Cache recurring spatial signatures, without inspecting turn outcomes."""

import json
import pickle
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0151-stereo-entries"))
from spatial import OUT as ORIGINAL
from spatial import F, scan

# isort: split
from scan import MAIN
from scan import OUT as INPUT

OUT = F.DATA / "experiments" / HERE.name


def read(p):
    with p.open("rb") as f:
        return pickle.load(f)


def capture(p):
    r = read(p)
    if r["species"] == MAIN:
        return "skip"
    try:
        x = scan(r)
    except (OSError, ValueError, RuntimeError) as exc:
        return "error_" + type(exc).__name__
    if isinstance(x, str):
        return x
    return x | {"species": r["species"], "end": len(r["env"])}


def generate():
    jobs = sorted(INPUT.glob("[0-9]*.pkl"))
    OUT.mkdir(exist_ok=True, parents=True)
    counts = Counter()
    groups = {0: [], 1: []}
    with (
        F.Run("0197 spatial samples", ["streams"]).stage("streams") as stage,
        ProcessPoolExecutor(6) as executor,
    ):
        for i, x in enumerate(executor.map(capture, jobs, chunksize=6), 1):
            if isinstance(x, str):
                counts[x] += 1
            else:
                groups[x["half"]].append(x)
            if i % 100 == 0 or i == len(jobs):
                stage.update(i, len(jobs))
    for k, g in groups.items():
        (OUT / f"other{k}.json").write_text(json.dumps(g))
    print(counts, {k: len(g) for k, g in groups.items()})


def rows(half, extra=False):
    if extra:
        return json.loads((OUT / f"other{half}.json").read_text())
    files = json.loads((ORIGINAL / f"split{half}.json").read_text())["rows"]
    return [
        r | {"species": MAIN, "end": len(read(INPUT / f"{r['id']}.pkl")["env"])}
        for r in files
    ]


if __name__ == "__main__":
    generate()
