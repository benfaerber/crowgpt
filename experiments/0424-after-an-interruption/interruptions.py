"""Separate an adult's own call history from its response to the young."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0423-one-more-pulse")]

sys.path.insert(0, str(HERE.parents[1] / "crowgpt/src"))

import pulse_wait as pw  # isort: skip
from crowgpt.progress import Run  # isort: skip

__all__ = ["Run", "pw"]

import numpy as np
from numba import njit

SHIFTS = np.r_[0, np.arange(-60000, -14999, 100), np.arange(15000, 60001, 100)].astype(np.int64)
N = 9999
KEYS = ("five", "second", "ten", "count_first", "count_second", "parent_ten")
ADULT = 2


def arrays(session, who, tag=False):
    events = [
        c
        for c in session.calls
        if (c.who == ADULT) == (who == ADULT) and c.valid and (not tag or c.label)
    ]
    t = np.array([[c.start, c.first, c.end] for c in events], dtype=np.int64).reshape(-1, 3)
    assert len(t) == 0 or np.all(np.diff(t[:, 0]) > 0)
    if len(t):
        assert np.all(t[:, 0] // 2400000 == t[0, 0] // 2400000)
    return t % 2400000


@njit(cache=True)
def count(a, b, t, e, move, late):
    """Use the last covering adult start. Rare nested calls can still be active."""
    out = np.zeros((len(move), 2, 8), np.int64)
    for pos, d in enumerate(move):
        for k in range(len(t)):
            now = t[k] + d
            off = e[k] + d
            j = np.searchsorted(a, now)
            if j < len(a) and a[j] == now:
                continue
            previous = j - 1
            # The latest opening can end before an earlier, longer one.
            if j >= 2 and now >= b[j - 1] and now < b[j - 2]:
                previous = j - 2
            status = int(previous >= 0 and now < b[previous])
            if late and status and now - a[previous] < 500:
                continue
            i = np.searchsorted(a, off)
            f = np.searchsorted(a, off + 5000)
            h = np.searchsorted(a, off + 10000)
            row = out[pos, status]
            row[0] += 1
            row[1] += int(f > i)
            row[2] += int(h > f)
            row[3] += int(h > i)
            row[4] += f - i
            row[5] += h - f
            if j and b[j - 1] >= now - 10000 and b[j - 1] <= 1790000:
                # In ordinary trials the youngster can start after some of the
                # ten seconds have already elapsed. Retain this for diagnosis only.
                row[6] += 1
                row[7] += int(np.searchsorted(a, b[j - 1] + 10000) > np.searchsorted(a, b[j - 1]))
    return out


def tally(session, move=SHIFTS, tag=False, first=False, late=False):
    x = arrays(session, ADULT)
    # There are no longer chains of overlapping adult starts.
    assert np.all(x[2:, 0] >= x[:-2, 2])
    v = arrays(session, 0, tag)
    use = (v[:, 0] >= 60000) & (v[:, 2] <= 1730000)
    return count(x[:, 0], x[:, 2], v[use, 0], v[use, 1 if first else 2], move, late)


def rolling(totals, keys, n=N, seed=424):
    """Resample a whole shared clock shift for each recording."""
    rng = np.random.default_rng(seed)
    result = np.zeros((n + 1, 5, 2, 2, 8), np.int64)
    for z, (g, twin) in zip(totals, keys):
        index = np.r_[0, rng.integers(1, len(z), size=n)]
        result[:, g, twin] += z[index]
    return result


def summarize(x, key):
    j = KEYS.index(key)
    a, b = (0, 1 + j) if j != 5 else (6, 7)
    # Rows are placements, twin groups, youngsters and interruption status.
    n = x[..., a]
    r = x[..., b]
    if not np.all(n[0] > 0):
        raise ValueError("A youngster has no actual control or interruption")
    ok = np.all(n > 0, axis=(1, 2, 3))
    rates = (r[ok] / n[ok]).mean(2)
    block = rates[:, :, 1] - rates[:, :, 0]
    overall = rates.mean(1)
    diff = block.mean(1)
    shifted = diff[1:]
    p_low = (1 + np.sum(shifted <= diff[0] + 1e-12)) / len(diff)
    p_high = (1 + np.sum(shifted >= diff[0] - 1e-12)) / len(diff)
    out = {
        "real_n": n[0].sum((0, 1)).tolist(),
        "mean_shift_n": n[ok][1:].sum((1, 2)).mean(0).tolist(),
        "real_y": r[0].sum((0, 1)).tolist(),
        "eligible_draws": len(shifted),
        "real": overall[0].tolist(),
        "shift": overall[1:].mean(0).tolist(),
        "real_difference": float(diff[0]),
        "shift_difference": float(shifted.mean()),
        "shift_interval": np.quantile(shifted, [0.025, 0.975]).tolist(),
        "difference_after_shift": float(diff[0] - shifted.mean()),
        "p": float(min(1.0, 2 * min(p_low, p_high))),
        "cohorts": block[0].tolist(),
        "cohorts_shift": block[1:].mean(0).tolist(),
        "interrupted_difference": float(overall[0, 1] - overall[1:, 1].mean()),
        "ordinary_difference": float(overall[0, 0] - overall[1:, 0].mean()),
    }
    return out


def score(records, stage, older=False, **opts):
    records = [v for v in records if not older or v.column >= 5]
    q = []
    for i, s in enumerate(records):
        q.append(tally(s, **opts))
        if i % 20 == 0 or i == len(records) - 1:
            stage.update(i + 1, len(records))
    tab = rolling(q, [(s.family, s.children[0]) for s in records])
    return {"sessions": len(records), **{k: summarize(tab, k) for k in KEYS}}


SPECS = {
    "main": {},
    "half": {"late": True},
    "code_one": {"tag": True},
    "first": {"first": True},
    "later": {"older": True},
}
