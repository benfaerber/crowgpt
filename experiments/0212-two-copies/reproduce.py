"""Rerun 0196 through 0212 against the existing local corpus and compare aggregates."""

import hashlib
import os
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
EXPERIMENTS = PROJECT / "experiments"
PARTS = ("main0", "main1", "other0", "other1")


def directory(i):
    (where,) = EXPERIMENTS.glob(f"{i:04d}-*")
    return where


def commands():
    yield 196, "run"
    yield 197, "catalog"
    for tag in PARTS:
        yield 197, "run", tag
    yield 197, "placebo"
    yield 198, "run"
    yield 199, "run"
    yield 200, "overlay"
    yield 200, "run"
    yield 201, "make"
    yield 201, "run"
    yield 202, "run"
    yield 203, "run"
    for tag in PARTS:
        yield 204, "run", tag
    yield 204, "placebo"
    yield 204, "inspect_pairs"
    yield 205, "mixture"
    yield 205, "run"
    for h in ["0", "1"]:
        yield 206, "run", h
        yield 207, "run", h
        yield 208, "prepare", h
        yield 208, "run", h
    yield 209, "run"
    yield 210, "insertion"
    yield 210, "run"
    yield 211, "split", "--retrain"
    yield 211, "run", "0"
    yield 211, "run", "1"
    yield 211, "placebo"
    yield 212, "copies"
    yield 212, "run"
    yield 212, "audit"
    yield 201, "report"


def aggregates():
    return {
        p: hashlib.sha256(p.read_bytes()).hexdigest()
        for i in range(196, 213)
        for p in directory(i).glob("*.json")
    }


def main():
    from argparse import ArgumentParser

    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=int, default=196)
    first = parser.parse_args().start
    env = os.environ | {
        "OPENBLAS_NUM_THREADS": "1",
        "OMP_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
    }
    sys.path.insert(0, str(PROJECT / "crowgpt/src"))
    from crowgpt.progress import Run

    before = aggregates()
    steps = [item for item in commands() if item[0] >= first or item[1] == "report"]
    with Run("0196 through 0212 reproduction", ["analyses"]).stage("analyses") as stage:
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
