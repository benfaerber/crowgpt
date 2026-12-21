"""Rerun 0213 through 0228 against the existing local corpus and compare aggregates."""

import hashlib
import os
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
EXPERIMENTS = PROJECT / "experiments"


def directory(i):
    (where,) = EXPERIMENTS.glob(f"{i:04d}-*")
    return where


def commands():
    for n, steps in [
        (213, "rattle run"),
        (214, "run"),
        (215, "index explore run"),
        (216, "run"),
        (217, "run"),
        (218, "transfer run audit"),
        (219, "run"),
        (220, "archive run"),
        (221, "render run"),
        (222, "sheets run"),
        (223, "matches classify run"),
        (224, "run"),
        (225, "run"),
        (226, "run"),
        (227, "run"),
        (228, "media run"),
    ]:
        for name in steps.split():
            yield n, name


def aggregates():
    return {
        p: hashlib.sha256(p.read_bytes()).hexdigest()
        for i in range(213, 229)
        for p in directory(i).glob("*.json")
    }


def main():
    from argparse import ArgumentParser

    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=int, default=213)
    first = parser.parse_args().start
    env = os.environ | {
        "OPENBLAS_NUM_THREADS": "1",
        "OMP_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
    }
    sys.path.insert(0, str(PROJECT / "crowgpt/src"))
    from crowgpt.progress import Run

    before = aggregates()
    steps = [item for item in commands() if item[0] >= first]
    with Run("0213 through 0228 reproduction", ["analyses"]).stage("analyses") as stage:
        for j, (i, script, *args) in enumerate(steps):
            program = directory(i) / (script + ".py")
            print("Running", program.name, i, *args, flush=True)
            stage.update(j, len(steps), extra=f"{i:04d} {script}")
            subprocess.run(
                [sys.executable, program, *args], cwd=PROJECT, env=env, check=True
            )
        stage.update(len(steps), len(steps))
    after = aggregates()
    print(len(after), "aggregate files")
    for p in sorted(set(before) | set(after)):
        if before.get(p) != after.get(p):
            print("Changed", p.relative_to(PROJECT))
    if before != after:
        raise SystemExit("Compare the changed aggregates.")
    print("All aggregate hashes match.")


if __name__ == "__main__":
    main()
