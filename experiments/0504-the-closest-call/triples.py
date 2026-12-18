import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0469-decisions-on-the-last-day"))
import listening_log as ll  # isort: skip

import json

import numpy as np

sys.path.insert(0, str(HERE.parent / "0471-yesterdays-rule"))
import overnight as ov  # isort: skip

from scipy.stats import binomtest, chi2_contingency


def triples(a, offset=0, gap=1):
    """Two preceding trials and terminal probe with a specified spacing."""
    idx = a["index"]
    t = np.flatnonzero(
        (idx >= offset + gap + 1) & ((idx - offset) % (gap + 2) == gap + 1) & ~a["disputed"]
    )
    x = t - gap - 1
    y = t - 1
    assert np.all(a["session"][x] == a["session"][t])
    c = a["call"]
    g = a["goal"]
    ok = (c[x] != g[x]) & (c[y] != g[y]) & (c[t] != g[t]) & ((c[x] == c[t]) ^ (c[y] == c[t]))
    return tuple(u[ok] for u in [x, y, t])


def compare(ids, near, wait, draws=0, seed=504):
    idx = ids.astype(int) * 2 + near
    n = np.bincount(idx, minlength=24).reshape(12, 2)
    w = np.bincount(idx[wait], minlength=24).reshape(12, 2)
    both = n.min(axis=1) > 0
    if not both.any():
        return {"n": len(ids)}
    n = n[both]
    w = w[both]
    r = w / n
    delta = r[:, 1] - r[:, 0]
    result = {
        "n": len(ids),
        "usable": int(n.sum()),
        "represented": int(both.sum()),
        "positive": int((delta > 0).sum()),
        "negative": int((delta < 0).sum()),
        "wait": w.sum(0).tolist(),
        "trials": n.sum(0).tolist(),
        "rates": r.mean(0).tolist(),
        "delta": float(delta.mean()),
        "individual": delta.tolist(),
    }
    if draws:
        rng = np.random.default_rng(seed)
        k = w.sum(1)
        selectors = rng.hypergeometric(k, n.sum(1) - k, n[:, 1], size=(draws, len(n)))
        d = (selectors / n[:, 1] - (k - selectors) / n[:, 0]).mean(1)
        tail = 1 + int((np.abs(d) >= abs(delta.mean()) - 1e-12).sum())
        result["shuffle"] = {
            "draws_plus_one": draws + 1,
            "tail": tail,
            "p": tail / (draws + 1),
            "quantiles": np.quantile(d, [0.025, 0.5, 0.975]).tolist(),
        }
        result["rows"] = np.column_stack([np.flatnonzero(both) + 1, n, w]).tolist()
    return result


def balance(a, t, near):
    key = a["call"][t] * 2 + near
    num = np.bincount(key, minlength=22).reshape(11, 2)
    pos = a["index"][t] / np.bincount(a["session"])[a["session"][t]]
    return {
        "near": int(near.sum()),
        "total": len(t),
        "binomial": float(binomtest(near.sum(), len(t)).pvalue),
        "calls": num.tolist(),
        "heterogeneity": float(chi2_contingency(num).pvalue),
        "position": [float(pos[~near].mean()), float(pos[near].mean())],
    }


def by_order(a, offset, primary=False):
    x, y, t = triples(a, offset)
    c = a["call"]
    v = a["voice"]
    named = ~np.char.startswith(v, "Unknown")
    near = c[y] == c[t]
    prior = np.where(near, y, x)
    earlier = ~near
    allowed = named[x] & named[y] & named[t] & (v[t] != v[x]) & (v[t] != v[y])
    wait = a["peck"] == 0
    good = a["keep"]
    ids = a["bird"][t]

    def report(q, obs=wait[t], draws=0):
        return compare(ids[q], near[q], obs[q], draws)

    out = {"main": report(allowed, draws=99999 if primary else 0)}
    if not primary:
        return out
    assert (c[t] == c[prior]).all() and np.all(earlier == (c[x] == c[t]))
    old = np.full(int(a["session"].max()) + 1, -1)
    sw = ov.calendar(a)
    old[sw.index] = sw.old
    yesterday = old[a["session"][t]]
    rapid = (a["rt"][t] >= 0) & (a["rt"][t] < 500000)
    out.update(
        balance=balance(a, t[allowed], near[allowed]),
        prior=report(allowed & (a["index"][x] > 0), wait[x - 1]),
        rapid=report(allowed, rapid),
        accepted=report(allowed & good[t]),
        good_all=report(allowed & good[x] & good[y] & good[t]),
        first=report(allowed & a["first"][t]),
        early=report(allowed & (a["index"][t] < 200)),
        later=report(allowed & (a["index"][t] >= 200)),
        same_voice=report(named[prior] & named[t] & (v[t] == v[prior])),
        unrestricted=report(np.ones(len(x), bool)),
        same_yesterday=report(allowed & (c[t] == yesterday)),
        different_yesterday=report(allowed & (yesterday >= 0) & (c[t] != yesterday)),
        after_wait=report(allowed & wait[prior]),
        after_peck=report(allowed & ~wait[prior]),
        both_wait=report(allowed & wait[x] & wait[y]),
        both_peck=report(allowed & ~wait[x] & ~wait[y]),
        only_match_wait=report(allowed & (wait[prior]) & ~wait[np.where(near, x, y)]),
        only_match_peck=report(allowed & ~wait[prior] & wait[np.where(near, x, y)]),
        boxes=[report(allowed & (a["box"][t] == u)) for u in np.unique(a["box"])],
    )
    return out


def main():
    a = ll.cached()
    out = by_order(a, 0, True)
    out["offsets"] = [by_order(a, o)["main"] for o in (1, 2)]
    m = out["main"]
    out["passes"] = bool(
        abs(m["delta"]) >= 0.03
        and m["shuffle"]["p"] <= 0.05
        and m["positive" if m["delta"] > 0 else "negative"] >= 9
        and all(r["delta"] * m["delta"] > 0 for r in out["offsets"])
    )
    (HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    return out
