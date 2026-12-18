"""Evaluate all the held-out days against the reference tables."""

from assess import analyze
from stream import HERE, OUT, roster

if __name__ == "__main__":
    analyze(OUT, roster(), HERE / "results.json")
