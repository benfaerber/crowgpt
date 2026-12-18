"""Re-read unmodified cells and check the main response counts by interval comparisons."""

import itertools
import json
from collections import Counter

import interruptions as i
import numpy as np
from scipy.io import loadmat


def track(record, letter):
    def a(name):
        return record[letter + name][0, 0].reshape(-1).astype(float)

    t, v, u, w = [a(who) for who in ("starts", "finish", "starts2", "finish2")]
    ok = np.isfinite(t + v) & (t < v) & (np.isnan(u) | ((u >= v) & (w > u)))
    start = np.round(1000 * t).astype(np.int64)
    end = np.round(1000 * np.where(np.isnan(w), v, w)).astype(np.int64)
    _, ids, counts = np.unique(start, return_inverse=True, return_counts=True)
    keep = ok & (counts[ids] == 1)
    return np.column_stack([start[keep], end[keep]])


def count(adult, young, moves):
    a, b = adult.T
    x, y = young.T
    good = (x >= 60000) & (y <= 1730000)
    tab = np.zeros((len(moves), 2, 6), np.int64)
    for j, d in enumerate(moves):
        begin = x[good, None] + d
        end = y[good, None] + d
        enters = ((begin > a) & (begin < b)).any(1)
        eligible = ~(begin == a).any(1)
        offsets = a - end
        m = ((offsets >= 0) & (offsets < 5000)).sum(1)
        n = ((offsets >= 5000) & (offsets < 10000)).sum(1)
        for k in (0, 1):
            mask = eligible & (enters == k)
            vals = m[mask]
            later = n[mask]
            tab[j, k] = [
                len(vals),
                (vals > 0).sum(),
                (later > 0).sum(),
                (vals + later > 0).sum(),
                vals.sum(),
                later.sum(),
            ]
    return tab


def main():
    raw = loadmat(i.pw.kt.SOURCE)
    other = i.pw.family_records()
    moves = np.array([0, -60000, -41300, -15000, 15000, 31000, 60000], np.int64)
    rows = []
    members = sorted(k for k in raw if k.endswith("_info"))
    tally = Counter()
    for f, name in enumerate(members):
        for r, j in itertools.product(range(4), range(1, 10)):
            source = raw[name][r, j]
            if not source.size:
                continue
            x, y = track(source, "A"), track(source, "B")
            dates = source["DateNum"][0, 0].size
            for s in range(dates):
                a, b = [v[v[:, 0] // 2_400_000 == s] - 2_400_000 * s for v in (x, y)]
                g = other[len(rows)]
                assert g.family == f and g.column == j and g.adult == r // 2 and g.children == (r % 2,)
                z = count(a, b, moves)
                np.testing.assert_equal(z, i.tally(g, moves)[:, :, :6])
                rows.append(z)
                tally["adult"] += len(a)
                tally["young"] += len(b)
    assert len(rows) == len(other)
    result = {
        "files": len(rows),
        "tracks": tally,
        "shifts": moves.tolist(),
        "totals": np.sum(rows, axis=0).tolist(),
    }
    (i.HERE / "audit.json").write_text(json.dumps(result, indent=1) + "\n")
    print(result["files"], result["tracks"], result["totals"][0])


if __name__ == "__main__":
    main()
