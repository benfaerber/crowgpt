"""How much people differ between hexagons, against people dealt to them at random."""

import numpy as np
from places import FEWEST_PEOPLE, MEASURES, Places

SHUFFLES = 2000


def between(values, edges):
    middle = values.mean()
    parts = np.split(values, edges)
    return sum(len(p) * (p.mean() - middle) ** 2 for p in parts) / ((values - middle) ** 2).sum()


def main():
    places, rng = Places(), np.random.default_rng(1)
    for m in MEASURES:
        groups = [
            v for v in places.people(places.cells, m.column).values() if len(v) >= FEWEST_PEOPLE
        ]
        values, edges = np.concatenate(groups), np.cumsum([len(g) for g in groups])[:-1]
        real = between(values, edges)
        dealt = np.array([between(rng.permutation(values), edges) for _ in range(SHUFFLES)])
        p = (1 + (dealt >= real).sum()) / (1 + SHUFFLES)
        print(f"{m.key}: {real:.3f} between hexagons, {dealt.mean():.3f} by chance, p = {p:.4f}")


if __name__ == "__main__":
    main()
