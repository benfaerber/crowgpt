"""Descriptive cross-caller coverage in the smaller population."""

from transitions import HERE, by, inventory, save, switches, trains


def describe(g):
    return {
        "all": inventory(g),
        "ordered": [inventory(v) for _, v in sorted(by(g, "sign").items())],
        "days": [
            [inventory(b) for _, b in sorted(by(v, "sign").items())]
            for _, v in sorted(by(g, "date").items())
        ],
    }


def main():
    h = trains(population="austria", keep_issues=True)
    g = switches(h)
    a = {
        "whole_file": inventory(switches(h, True)),
        "same_group": inventory(g),
        "mixed_allowed": inventory(switches(h, False, False)),
        "pairs": [
            describe(v) for v in sorted(by(g, "pair").values(), key=len, reverse=True)
        ],
    }
    print(a["whole_file"], a["same_group"], a["pairs"][0]["ordered"])
    save(HERE / "results.json", a)


if __name__ == "__main__":
    main()
