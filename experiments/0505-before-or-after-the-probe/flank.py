import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0469-decisions-on-the-last-day"))
import listening_log as ll  # isort: skip

import json

import numpy as np

sys.path.insert(0, str(HERE.parent / "0479-one-voice-two-sounds"))
import two_sounds as ts  # isort: skip

from dataclasses import dataclass

Run = ll.Run


@dataclass
class Ledger:
    listener: np.ndarray
    session: np.ndarray
    pos: np.ndarray
    target: np.ndarray
    wait: np.ndarray
    good: np.ndarray
    voice: np.ndarray
    call: np.ndarray
    family: np.ndarray
    file: np.ndarray
    named: np.ndarray
    include: np.ndarray


def categories():
    a = ll.cached()
    return Ledger(
        a["bird"],
        a["session"],
        a["index"],
        a["call"] == a["goal"],
        a["peck"] == 0,
        a["keep"],
        ll.group(a["voice"]),
        a["call"],
        ll.group(np.array(ll.FAMILY))[a["call"]],
        ll.group(a["stem"]),
        ~np.char.startswith(a["voice"], "Unknown"),
        ~a["disputed"],
    )


def identities():
    trials = ts.trials()

    def codes(key):
        return np.unique([getattr(r, key) for r in trials], return_inverse=True)[1]

    b, d, t, voice, c, stem = [
        codes(tag) for tag in ("listener", "date", "task", "speaker", "call", "filename")
    ]
    sess = np.cumsum(np.r_[False, (np.diff(b) != 0) | (np.diff(d) != 0) | (np.diff(t) != 0)])
    pos = np.arange(len(b)) - np.flatnonzero(np.r_[True, np.diff(sess) != 0])[sess]
    wait = np.array([bool(r.wait) for r in trials])
    good = wait | np.array([r.rt >= 0.5 for r in trials])
    target = np.array([r.target for r in trials])
    use = ~np.isin(sess, np.unique(sess[1:][(np.diff(sess) == 0) & (np.diff(c) != 0)]))
    return Ledger(b, sess, pos, target, wait, good, voice, c, c, stem, np.ones(len(b), bool), use)


@dataclass
class Match:
    row: np.ndarray
    left: np.ndarray
    right: np.ndarray
    probe: np.ndarray
    sign: np.ndarray
    weight: np.ndarray


def positions(d, width, parity):
    """Disjoint pairs, full blocks only. Probe parity is opposite to endpoint parity."""
    n = np.bincount(d.session)
    assert width >= 2 and width % 2 == 0 and parity in (0, 1)
    block = 2 * width
    start = np.flatnonzero(d.include & (d.pos % block == 0) & (d.pos + block <= n[d.session]))
    left = (start[:, None] + np.arange(parity, width, 2)).ravel()
    right = left + width
    assert np.all(d.session[left] == d.session[right])
    assert np.all(d.pos[right] == d.pos[left] + width)
    return left, right


def match(d, mode="call", width=20, parity=0, positive=False, allow_repeat=False, before=False):
    left, right = positions(d, width, parity)
    accepted = (d.target == positive) & d.include
    holds = accepted[left] & accepted[right]
    if before:
        holds &= d.pos[left] >= width
    x, y = left[holds], right[holds]
    unit = getattr(d, "voice" if mode == "identity" else mode)
    q = unit[x] != unit[y]
    if mode != "identity":
        q &= d.named[x] & d.named[y]
    x, y = x[q], y[q]
    t = x[:, None] + np.arange(1, width, 2) - (width if before else 0)
    assert np.all(d.session[t] == d.session[x, None])
    v = accepted[t] & ((unit[t] == unit[x, None]) ^ (unit[t] == unit[y, None]))
    if mode != "identity":
        v &= d.named[t]
    if mode in ("voice", "family"):
        v &= (d.call[t] != d.call[x, None]) & (d.call[t] != d.call[y, None])
    if not allow_repeat:
        other = d.file if mode in ("identity", "voice") else d.voice
        v &= (other[t] != other[x, None]) & (other[t] != other[y, None])
    row, col = np.nonzero(v)
    p = t[row, col]
    x, y = x[row], y[row]
    assert (d.pos[p] % 2 != parity).all()
    probes = accepted & (d.pos % 2 != parity)
    count = np.bincount(d.session[probes], minlength=d.session.max() + 1)
    w = np.bincount(d.session[probes & d.wait], minlength=len(count))
    center = w / np.maximum(count, 1)
    sign = np.where(unit[p] == unit[x], 1, -1)
    weight = 2 * sign * (d.wait[p] - center[d.session[p]])
    return Match(row, x, y, p, sign, weight)


def between(y, z, group):
    earlier = z > 0

    def mean(h):
        den = np.bincount(group[h], minlength=group.max() + 1)
        num = np.bincount(group[h], weights=y[h], minlength=len(den))
        return num / np.maximum(den, 1), den

    a, n = mean(earlier)
    b, m = mean(~earlier)
    ok = (n > 0) & (m > 0)
    return float((a - b)[ok].mean()) if ok.any() else None


def describe(d, m, q=None):
    if q is None:
        q = np.ones(len(m.row), bool)
    if not q.any():
        return {"uses": 0}
    t = m.probe[q]
    ids = d.listener[t]
    s = m.sign[q]
    w = d.wait[t]
    n = np.bincount(ids)
    theta = (np.bincount(ids, weights=m.weight[q]) / np.maximum(n, 1))[n > 0]
    return {
        "uses": len(t),
        "probes": len(np.unique(t)),
        "pairs": len(np.unique(m.row[q])),
        "earlier": [int(w[s > 0].sum()), int((s > 0).sum())],
        "later": [int(w[s < 0].sum()), int((s < 0).sum())],
        "listeners": len(theta),
        "negative": int((theta < 0).sum()),
        "estimate": float(theta.mean()),
        "individual": theta.tolist(),
        "raw": between(w, s, ids),
    }


def pair_weights(d, m, values):
    ids = d.listener[m.probe]
    total = np.bincount(ids)
    g = np.bincount(m.row, weights=values / total[ids] / np.count_nonzero(total))
    return g[g != 0]


def randomize(d, m, obs, stage, draws=19999):
    weights = pair_weights(d, m, m.weight)
    balance = pair_weights(d, m, m.sign)
    assert abs(weights.sum() - obs["estimate"]) < 1e-10
    rng = np.random.default_rng(505)

    def permute(u):
        out = []
        for j in range(0, draws, 300):
            z = rng.integers(2, size=(min(draws - j, 300), len(u)), dtype=np.int8)
            out.append((2 * z - 1) @ u)
            stage.update(j + len(out[-1]), draws)
        return np.concatenate(out)

    null = permute(weights)
    coin = permute(balance)
    theta = np.array(obs["individual"])
    flips = np.zeros(1)
    for e in theta:
        flips = np.r_[flips + e, flips - e]
    flips /= len(theta)
    return {
        "pairs": len(weights),
        "n": draws + 1,
        "lower": int(1 + (null <= weights.sum() + 1e-12).sum()),
        "upper": int(1 + (null >= weights.sum() - 1e-12).sum()),
        "quantiles": np.quantile(null, [0.025, 0.5, 0.975]).tolist(),
        "balance": float(balance.sum()),
        "two_sided_balance": int(1 + (abs(coin) >= abs(balance.sum()) - 1e-12).sum()),
        "listener_flips": len(flips),
        "listener_low": int((flips <= weights.sum() + 1e-12).sum()),
        "listener_high": int((flips >= weights.sum() - 1e-12).sum()),
    }


def details(d, mode, stage):
    a = match(d, mode)
    x, y, p = a.left, a.right, a.probe
    obs = describe(d, a)
    null = randomize(d, a, obs, stage)
    out = {"main": obs, "shuffle": null}
    for label, kind in {
        "parity": {"parity": 1},
        "before": {"before": True},
        "repeats": {"allow_repeat": True},
        **{str(n): {"width": n} for n in [6, 10, 40, 80]},
    }.items():
        out[label] = describe(d, match(d, mode, **kind))
    out.update(
        good_probe=describe(d, a, d.good[p]),
        all_good=describe(d, a, d.good[x] & d.good[y] & d.good[p]),
        early=describe(d, a, d.pos[p] < 200),
        late=describe(d, a, d.pos[p] >= 200),
    )
    for w in [1, 5, 11, 15]:
        k = (p - x >= w) & (p - x < {1: 5, 5: 11, 11: 15, 15: 21}[w])
        out["lag_" + str(w)] = describe(d, a, k)
    if mode == "identity":
        out["positive"] = describe(d, match(d, mode, positive=True))
    else:
        for field in ("family", "voice"):
            out[field] = describe(d, match(d, field))
    out["passes"] = bool(
        obs["estimate"] <= -0.01
        and obs["negative"] * 3 >= obs["listeners"] * 2
        and null["lower"] <= null["n"] * 0.05
        and null["listener_low"] <= null["listener_flips"] * 0.05
        and out["parity"]["estimate"] < 0
    )
    return out


def main():
    job = Run("0505 Before or after the probe", ["input", "type", "identity"])
    with job.stage("input"):
        a = categories()
        b = identities()
    out = {}
    with job.stage("type") as st:
        out["type"] = details(a, "call", st)
    with job.stage("identity") as st:
        out["identity"] = details(b, "identity", st)
    (HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    return out
