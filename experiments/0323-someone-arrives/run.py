"""The whole experiment in order. Reading the strips is done by eye, so the
run stops after drawing them unless `labels.json` is already there.

    python3 experiments/0323-someone-arrives/run.py            everything
    python3 experiments/0323-someone-arrives/run.py score      from the frozen marks and stored calls
"""

from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
EYE = REPO / "data" / "venvs" / "video-index" / "bin" / "python"
EAR = REPO / "pipelines" / "representation" / ".venv-birdnet" / "bin" / "python"


@dataclass(frozen=True)
class Step:
    python: Path
    script: str
    mode: str = ""

    def run(self):
        quiet = {"CUDA_VISIBLE_DEVICES": "", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "TF_CPP_MIN_LOG_LEVEL": "3"}
        command = ["nice", "-n", "10", str(self.python), str(HERE / self.script), *self.mode.split()]
        subprocess.run(command, env=os.environ | quiet, cwd=REPO, check=True)


FIND = [Step(EYE, "moments.py"), Step(EAR, "listen.py", "gate"), Step(EAR, "duplicates.py"), Step(EAR, "mixtures.py"),
        Step(EAR, "compare.py", "power"), Step(EYE, "sheets.py", "arrivals"), Step(EYE, "sheets.py", "raptors"),
        Step(EYE, "sheets.py", "reread")]
HEAR = [Step(EAR, "listen.py", "events")]
SCORE = [Step(EAR, "compare.py", "score")]


def main(only_score: bool):
    steps = SCORE if only_score else FIND + HEAR + SCORE
    for step in steps:
        if step in HEAR and not (HERE / "labels.json").exists():
            raise SystemExit("Strips are drawn. Type the marks, then `marks.py freeze`, then run this again.")
        step.run()


if __name__ == "__main__":
    main(only_score=sys.argv[1:] == ["score"])
