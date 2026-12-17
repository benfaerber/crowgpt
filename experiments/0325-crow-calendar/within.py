"""Compare a person's own recording days with each other, and let people, never calls, carry the uncertainty."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

BOOTSTRAPS = 5000
PERMUTATIONS = 10000


@dataclass
class Design:
    """Outcome, the column under test, and nuisance columns, all centred within person."""

    y: np.ndarray
    test: np.ndarray
    nuisance: np.ndarray
    who: np.ndarray
    groups: list[np.ndarray] = field(init=False)

    def __post_init__(self):
        order = np.argsort(self.who, kind="stable")
        self.y, self.test, self.nuisance, self.who = (a[order] for a in (self.y, self.test, self.nuisance, self.who))
        edges = np.flatnonzero(np.r_[True, self.who[1:] != self.who[:-1], True])
        self.groups = [np.arange(a, b) for a, b in zip(edges[:-1], edges[1:])]
        self.people = np.repeat(np.arange(len(self.groups)), np.diff(edges))
        self.y, self.test, self.nuisance = self._centre(self.y), self._centre(self.test), self._centre(self.nuisance)

    def _centre(self, x: np.ndarray) -> np.ndarray:
        counts = np.bincount(self.people)
        if x.ndim == 1:
            return x - (np.bincount(self.people, x) / counts)[self.people]
        return np.stack([self._centre(c) for c in x.T], axis=1) if x.shape[1] else x

    @property
    def informative(self) -> int:
        return int(sum(np.ptp(self.test[g]) > 1e-9 for g in self.groups))


class WithinPerson:
    """Least squares on person-centred days, with a person bootstrap and a within-person permutation."""

    def __init__(self, y, test, nuisance, who, seed: int = 0):
        y, test, who = np.asarray(y, float), np.asarray(test, float), np.asarray(who)
        nuisance = np.asarray(nuisance, float).reshape(len(y), -1)
        keep = np.isfinite(y) & np.isfinite(test) & np.isfinite(nuisance).all(axis=1)
        self.design = Design(y[keep], test[keep], nuisance[keep], who[keep])
        self.rng = np.random.default_rng(seed)
        self.columns = np.c_[self.design.test, self.design.nuisance]

    def coefficients(self) -> np.ndarray:
        return np.linalg.lstsq(self.columns, self.design.y, rcond=None)[0]

    def _moments(self):
        x, y, people = self.columns, self.design.y, self.design.people
        size = len(self.design.groups)
        xx = np.zeros((size, x.shape[1], x.shape[1]))
        xy = np.zeros((size, x.shape[1]))
        np.add.at(xx, people, x[:, :, None] * x[:, None, :])
        np.add.at(xy, people, x * y[:, None])
        return xx, xy

    def bootstrap(self) -> np.ndarray:
        xx, xy = self._moments()
        size, out = len(xx), []
        ridge = 1e-9 * np.eye(xx.shape[1])
        for _ in range(BOOTSTRAPS):
            weight = np.bincount(self.rng.integers(0, size, size), minlength=size).astype(float)
            out.append(np.linalg.solve(np.tensordot(weight, xx, 1) + ridge, weight @ xy)[0])
        return np.array(out)

    def permutation_p(self) -> float:
        design = self.design
        if design.nuisance.shape[1]:
            def residual(v):
                return v - design.nuisance @ np.linalg.lstsq(design.nuisance, v, rcond=None)[0]
        else:
            def residual(v):
                return v
        y, test = residual(design.y), residual(design.test)
        observed = abs(test @ y)
        hits = 0
        for _ in range(PERMUTATIONS):
            order = np.lexsort((self.rng.random(len(y)), design.people))
            hits += abs(test[order] @ y) >= observed - 1e-12
        return (hits + 1) / (PERMUTATIONS + 1)

    def report(self, permute: bool = True) -> dict:
        boot = self.bootstrap()
        out = {"effect": float(self.coefficients()[0]), "ci95": np.percentile(boot, [2.5, 97.5]).tolist(),
               "se": float(boot.std()), "people": self.design.informative, "days": len(self.design.y)}
        if permute:
            out["p"] = self.permutation_p()
        return out


def holm(ps: dict[str, float]) -> dict[str, float]:
    out, running = {}, 0.0
    for rank, name in enumerate(sorted(ps, key=ps.get)):
        running = max(running, min(1.0, (len(ps) - rank) * ps[name]))
        out[name] = running
    return out
