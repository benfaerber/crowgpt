import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0188-solo-or-duet"))
from duet import experiment, save

if __name__ == "__main__":
    save(
        HERE / "results.json",
        {"others": experiment(other=True), "reverse": experiment(reverse=True)},
    )
