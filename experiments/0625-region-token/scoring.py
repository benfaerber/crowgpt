"""Paired contrasts for a complete grid of microphone x random row x request."""

import numpy as np

from crowgpt.region import REGIONS
from study import ARMS, EAST, SEED, WEST

DRAWS = 10_000
W = [ARMS.index(name) for name in WEST]
E = [ARMS.index(name) for name in EAST]
IW = ARMS.index("Interior West")
UNKNOWN = ARMS.index("unknown")


def interval(values):
    """The first entry is the actual sample. Only resamples enter the interval."""
    if not np.isfinite(values[0]):
        return None
    return [float(values[0]), *np.nanpercentile(values[1:], [2.5, 97.5]).tolist()]


def west_contrast(rates):
    west = rates[..., W].mean(-1)
    east = rates[..., E].mean(-1)
    return west, east, west - east


class Experiment:
    """Share bootstrap rows across every request and control within each pin."""

    def __init__(self, pins, n, draws=DRAWS, block_size=1):
        self.pins, self.n = pins, n
        if n % block_size:
            raise ValueError("every block must have the same number of random rows")
        blocks = n // block_size
        rng = np.random.default_rng(SEED)
        self.weights = np.empty((len(pins), draws + 1, n))
        self.weights[:, 0] = 1
        for pin in range(len(pins)):
            counts = rng.multinomial(blocks, np.full(blocks, 1 / blocks), size=draws)
            self.weights[pin, 1:] = np.repeat(counts, block_size, axis=1)

    def rates(self, x):
        """Per-pin means. Missing values fall out separately in each resample."""
        assert x.shape == (len(self.pins), self.n, len(ARMS))
        total = self.weights @ np.isfinite(x).astype(float)
        hits = self.weights @ np.nan_to_num(x)
        with np.errstate(divide="ignore", invalid="ignore"):
            return hits / total

    def binary(self, values):
        """West votes (or probabilities) for each request, never pooled by frequency."""
        by_pin = self.rates(values)
        mean = by_pin.mean(0)
        west, east, diff = west_contrast(mean)
        _, _, pins = west_contrast(by_pin[:, 0])
        return {
            "balanced": interval(.5 + diff / 2), "west_minus_east": interval(diff),
            "west": interval(west), "east": interval(east),
            "interior_minus_east": interval(mean[:, IW] - east),
            "interior_minus_unknown": interval(mean[:, IW] - mean[:, UNKNOWN]),
            "california_minus_east": interval(mean[:, ARMS.index("California")] - east),
            "west_minus_unknown": interval(west - mean[:, UNKNOWN]),
            "unknown_minus_east": interval(mean[:, UNKNOWN] - east),
            "per_request": {name: interval(mean[:, j]) for j, name in enumerate(ARMS)},
            "by_pin": {pin: {
                "west_minus_east": float(pins[i]) if np.isfinite(pins[i]) else None,
                "n": np.isfinite(values[i]).sum(0).tolist(),
                "west_by_request": [float(x) if np.isfinite(x) else None for x in by_pin[i, 0]],
            } for i, pin in enumerate(self.pins)},
        }

    def compare(self, first, second):
        """Difference in the side contrast on the very same bouts, paired throughout."""
        paired = np.isfinite(first) & np.isfinite(second)
        both = np.where(paired, first - second, np.nan)
        _, _, gap = west_contrast(self.rates(both).mean(0))
        return interval(gap)

    def six(self, prediction):
        """Column k is the share called region k. Unknown has no right answer."""
        observed = np.isfinite(prediction)
        confusion = np.stack([(prediction == i).sum((0, 1)) for i in range(len(REGIONS))], -1)
        shares = np.stack([
            self.rates(np.where(observed, prediction == i, np.nan)).mean(0)
            for i in range(len(REGIONS))
        ], axis=-1)
        diagonal = np.diagonal(shares[:, :len(REGIONS)], axis1=1, axis2=2)
        accuracy = diagonal.mean(1)
        # Each matched unknown is given each possible target exactly once.
        baseline = shares[:, UNKNOWN].mean(1)
        return {
            "balanced": interval(accuracy), "unknown_as_each_target": interval(baseline),
            "gain_over_unknown": interval(accuracy - baseline),
            "per_region": {name: interval(diagonal[:, i]) for i, name in enumerate(REGIONS)},
            "confusion_counts": confusion.tolist(),
            "equal_pin_shares": [[float(x) if np.isfinite(x) else None for x in row]
                                 for row in shares[0]],
        }


def verdict(calls, six, judge, copy_flag):
    pins = list(calls["by_pin"].values())
    enough = min(min(pin["n"]) for pin in pins) >= 100
    positive = sum((pin["west_minus_east"] or 0) > 0 for pin in pins)
    if not judge["west_east"]:
        binary = "inconclusive judge"
    elif not enough:
        binary = "insufficient coverage"
    else:
        value, lo, _ = calls["balanced"]
        if value >= .60 and lo > .55 and positive >= 3 and not copy_flag:
            binary = "usable control"
        elif lo > .50:
            binary = "detectable only"
        else:
            binary = "null"
    if not judge["six"]:
        regions = "inconclusive judge"
    elif not enough:
        regions = "insufficient coverage"
    else:
        value, lo, _ = six["balanced"]
        regions = "usable control" if value >= .25 and lo > 1 / 6 and not copy_flag else (
            "detectable only" if lo > 1 / 6 else "null")
    return {"west_east": binary, "six_regions": regions, "enough_per_cell": enough,
            "positive_pins": positive, "memorisation_flag": copy_flag}
