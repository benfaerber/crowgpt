import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0163-pace-in-one-caw"))
from beats import compute, interior

if __name__ == "__main__":
    compute(HERE, interior)
