"""Independent comparison built from a second table, using only interval tests."""

import csv
import io
import json
import zipfile
from collections import Counter, defaultdict

import delay_course as dc
import numpy as np
from scipy.io import loadmat


def inputs():
    with zipfile.ZipFile(dc.op.mt.DIR / "adult.zip") as z:

        def contents(s):
            return z.read(next(k for k in z.namelist() if k.endswith("/metadata/" + s)))

        fps = float(loadmat(io.BytesIO(contents("fps.mat")))["fps"].item())
        reader = csv.reader(io.StringIO(contents("Fig_2_features.csv").decode("utf-8-sig")))
        next(reader)
        by_record = defaultdict(list)
        for r in reader:
            f, g = round(fps * float(r[3])), round(fps * float(r[8]))
            t = round(1000 * f / fps)
            u = round(1000 * (f + g) / fps)
            by_record[int(r[0])].append((int(r[2]), t, u))
    return by_record


def count(rows, key):
    roles = sorted({k for k, _, _ in rows})
    for role in roles:
        a = sorted((t, u) for v, t, u in rows if v == role and u <= 1800000)
        b = sorted((t, u) for v, t, u in rows if v != role and u <= 1800000)
        eligible = []
        for t, u in a:
            if u > 1790000 or any(v <= t < w for v, w in b):
                continue
            assert not any(v < t < w or t < v < u for v, w in a)
            eligible.append((t, u))

        def delay(v, a=a):
            return min([t - v for t, _ in a if t >= v] + [10000])

        for s, e in eligible:
            if any(c > s and c <= e for c, _ in b):
                continue
            following = [(v, w) for v, w in b if v > e]
            if not following:
                continue
            t, u = following[0]
            if not 2000 <= t - e < 5000 or t < 60000 or u > 1730000 or any(s < v <= t for v, _ in a):
                continue
            choices = []
            for x, y in eligible:
                if not 20000 <= abs(x - s) <= 300000 or abs(y - x - e + s) > 300:
                    continue
                q = y + t - e
                if y + u - e > 1790000 or any(x < v <= q for v, _ in a + b):
                    continue
                choices.append(delay(q))
            if choices:
                yield (key, role, s, t - e, delay(t), tuple(sorted(choices)))


def main():
    raw = inputs()
    direct = Counter(v for k, rows in raw.items() for v in count(rows, k))
    records, _, _ = dc.op.other()
    measured = dc.collect(records, {"main": {}})["main"]
    checked = Counter(
        (t.key, t.unit, t.anchor, t.lag, t.own, tuple(sorted(t.alternatives))) for t in measured
    )
    if direct != checked:
        raise ValueError(
            {"extra": (direct - checked).most_common(3), "missing": (checked - direct).most_common(3)}
        )
    by_id = defaultdict(list)
    cuts = np.arange(500, 10001, 500)
    for (_, k, _, _, value, alt), n in direct.items():
        assert n == 1
        by_id[k].append([[float(value < w), sum(z < w for z in alt) / len(alt)] for w in cuts])
    use = [rows for rows in by_id.values() if len(rows) >= 10]
    a, b = np.mean([np.mean(g, axis=0) for g in use], axis=0).T
    r = json.loads((dc.op.HERE / "results.json").read_text())["paired"]["main"]
    np.testing.assert_allclose([a, b], [r["observed"], r["control"]], atol=1e-12, rtol=0)
    out = {
        "source_rows": sum(len(g) for g in raw.values()),
        "episodes": len(direct),
        "comparisons": sum(len(t[-1]) for t in direct),
        "animals": len(use),
        "included": sum(map(len, use)),
        "restarts": [float(a[9]), float(b[9]), float(a[-1]), float(b[-1])],
    }
    (dc.op.HERE / "audit.json").write_text(json.dumps(out, indent=1) + "\n")
    print(out)


if __name__ == "__main__":
    main()
