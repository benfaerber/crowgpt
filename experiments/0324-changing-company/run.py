"""Counts only with --design, a synthetic check with --selftest, the planned analysis otherwise."""

import argparse

from analysis import Analysis, design, selftest
from company import HERE


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--design", action="store_true")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args()
    if a.design:
        design()
    elif a.selftest:
        selftest()
    else:
        Analysis().run(HERE / "results.json")


if __name__ == "__main__":
    main()
