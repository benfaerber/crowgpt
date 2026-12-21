import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0168-hidden-boundaries"))
from blind import main

if __name__ == "__main__":
    main(HERE, True)
