"""Response histograms for both anonymous sides at several scoring horizons."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "0400-which-way")]
import arrow_audit as audit  # isort: skip

import json
from functools import lru_cache

import numpy as np

BIN = 50_000
ENDS = (400, 500, 600, 700, 800, 900, 1000)


def result(folder):
    return json.loads((HERE.parent / folder / "results.json").read_text())


def ages(t, listener):
    pos = np.searchsorted(listener, t)
    bounds = np.r_[-(10**16), listener, 10**16]
    return np.searchsorted(audit.ls.BINS, t - bounds[pos], side="right"), bounds[pos + 1] - t


def histogram(t, s, g, recipient):
    """One unit per actual start, one split equally among its eligible comparison times."""
    cuts = np.r_[0, 1 + np.flatnonzero(np.diff(g)), len(g)]
    segment = np.repeat(np.arange(len(cuts) - 1), np.diff(cuts))
    x = t + segment * 10**12
    assert np.all(np.diff(x) >= 0)
    listener = x[s == recipient]
    index = np.flatnonzero(s != recipient)
    category, delay = ages(x[index], listener)
    quick = int(np.sum((delay >= 100_000) & (delay <= 800_000)))
    valid = (index != cuts[segment[index]]) & (delay > 0) & (x[index] - x[index - 1] >= 2_000_000)
    valid &= np.diff(x, append=10**16)[index] > 0
    choices = np.flatnonzero(valid)
    tables = {ms: {"n": 0, "actual": np.zeros(ms // 50, int), "base": np.zeros(ms // 50)} for ms in ENDS}
    for start in range(0, len(choices), 384):
        j = choices[start : start + 384]
        i = index[j]
        grid = x[i, None] + audit.ls.SHIFTS
        lo = x[cuts[segment[i]]] + 2_000_000
        hi = x[cuts[segment[i] + 1] - 1]
        group, lag = ages(grid, listener)
        previous = np.searchsorted(x, grid) - 1
        ok = (grid >= lo[:, None]) & (grid - x[previous] >= 2_000_000) & (group == category[j, None])
        for ms, table in tables.items():
            last = ms * 1000
            controls = ok & (grid <= hi[:, None] - last) & (x[i] <= hi - last)[:, None]
            total = controls.sum(1)
            keep = total > 0
            nb = ms // 50
            actual = delay[j][keep & (delay[j] <= last)]
            where = np.nonzero(controls & (lag <= last))
            # Half-open bins, except for the final bin which includes the horizon.
            table["n"] += int(keep.sum())
            table["actual"] += np.bincount(np.minimum(nb - 1, actual // BIN), minlength=nb)
            table["base"] += np.bincount(
                np.minimum(nb - 1, lag[where] // BIN), minlength=nb, weights=1 / total[where[0]]
            )
    return {
        "calls": len(listener),
        "quick": quick,
        "times": {
            ms: [v["n"], v["actual"].tolist(), v["base"].round(9).tolist()] for ms, v in tables.items()
        },
    }


def recover(v, lo=100, hi=800):
    n, a, b = v["times"][hi]
    hits = sum(a[lo // 50 :])
    expected = sum(b[lo // 50 :]) / n
    return n, hits, expected, hits / n - expected


@lru_cache(maxsize=1)
def tables():
    main = result("0397-which-side-listens")
    checks = result("0400-which-way")["direction"]["yoked"]
    source = result("0401-replay-clocks")
    design, _ = audit.sd.book()
    files = audit.sd.files()
    rows = []
    keys = main["main"]["groups"]["yoked"]["ids"]
    speakers = sorted({person for _, birds in design.values() for person in birds})
    assert len(speakers) == 21
    for i, k in enumerate(keys):
        raw = main["sessions"][str(k)]
        with np.load(files[k], allow_pickle=False) as f:
            names = f["names"].tolist()
            t, s, g = (f[key] for key in ("t", "side", "segment"))
        order = [names.index(u) for u in audit.codebook(k, names)]
        living = order.index(raw["bird_side"])
        backwards = audit.ls.compare(*audit.reversed_clock(t, s, g))
        items = []
        for side in order:
            h = histogram(t, s, g, side)
            h["reverse"] = backwards[side]["excess"]
            ref = raw["receivers"][side]
            n, hits, base, margin = recover(h)
            assert n == ref["matched"] and hits == ref["replies"]
            assert h["calls"] == raw["counts"][side]
            np.testing.assert_allclose(
                [base, margin], [ref["baseline"], ref["excess"]], rtol=0, atol=1e-10
            )
            items.append(h)
        correct = checks["margins"][str(k)]
        x, y = items[living], items[1 - living]
        assert x["quick"] - y["quick"] == correct["replies"]
        assert abs(x["reverse"] - y["reverse"] - correct["reverse"]) < 1e-10
        late = main["late_reply"]["groups"]["yoked"]["sessions"]["differences"][i]
        assert abs(recover(x, 200, 1000)[3] - recover(y, 200, 1000)[3] - late) < 1e-10
        ref = source["sessions"][str(k)]
        rows.append(
            {
                "id": k,
                "living": living,
                "person": speakers.index(design[k][1][0]) + 1,
                "sides": items,
                "source": ref["source"],
                "weak": [ref[a]["minimum"] for a in ("original", "replayed", "drop_leak")],
                "matched": ref["aligned"]["at_50"],
            }
        )
    assert sum(r["matched"] for r in rows) == 109750
    assert len({r["person"] for r in rows}) == 11
    return rows
