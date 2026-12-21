"""Prespecified clock test on identified crows."""

from rhythm import HERE, analyze

# isort: split
from subjects import save


def main():
    a = analyze()
    print(a["primary"]["slow"], a["primary"]["gap"], a["primary"]["last_vs_first"])
    for k, w in a["population"].items():
        print(k, w["sequences"], w["slow"])
    save(HERE / "results.json", a)


if __name__ == "__main__":
    main()
