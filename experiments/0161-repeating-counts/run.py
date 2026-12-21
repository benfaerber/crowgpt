"""Look for repetition of train length beyond within-file count frequencies."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0160-rhythm-across-pauses"))
from order import run
from sequences import groups, load

if __name__ == "__main__":
    run(HERE, groups(load()), True)
