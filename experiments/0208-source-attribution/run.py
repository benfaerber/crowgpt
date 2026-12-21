import sys

from assess import run

if __name__ == "__main__":
    run(int(sys.argv[1]), "--reuse" in sys.argv)
