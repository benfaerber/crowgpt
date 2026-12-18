import json

import numpy as np
import two_marks as tm

rm = tm.rm


def singles_and_doubles(span, pad, size):
    groups = []
    for a, b, k in sorted(span):
        if not groups or a >= groups[-1][1]:
            groups.append([a, b, [k]])
        else:
            groups[-1][1] = max(groups[-1][1], b)
            groups[-1][2].append(k)
    singles = []
    doubles = []
    for a, b, who in groups:
        if min(a, size - b) < pad:
            continue
        if len(who) == 1:
            singles.append((a, b, who[0]))
        elif sorted(who) == [0, 1]:
            doubles.append((a, b, 2))
    return singles, doubles


def metrics(y, start, stop, sr):
    a, b = start, stop
    c, _w = rm.channel_scores(y, a, b, sr=sr)
    s, _ = rm.channel_scores(y, a, b, sr=sr, offset=0.075)
    q = c[:, :4].mean(1)
    p = np.sqrt(np.mean(y[a:b, :2] ** 2, 0))
    return {
        "weaker": float(min(q)),
        "stronger": float(max(q)),
        "shift": float(min(s[:, :4].mean(1))),
        "minimum_rms": float(min(p)),
        "ratio_rms": float(min(p) / max(max(p), 1.0e-14)),
        "ratio": float(min(q) / max(max(q), 1.0e-14)),
        "four": float(np.all(np.sign(c[0, :4] - c[1, :4]) == np.sign(q[0] - q[1]))),
    }


def long_pairs(k):
    with rm.raw(k) as f:
        names = list(f["recInfo"].attrs["radioChNames"])
        n = f["radioSignals"].shape[1]
        span = rm.spans(rm.table(k), names, n)
        p = round(0.1 * rm.SR)
        singles, doubles = singles_and_doubles(span, p, n)

        def score(a, b):
            sl = slice(a - p, b + p)
            x = np.r_[f["radioSignals"][:, sl], f["daqSignals"][:4, sl]].T.astype(float)
            return metrics(rm.ag.band(x, sr=rm.SR), p, p + b - a, rm.SR)

        out = []
        for a, b, _ in doubles:
            i, j, h = min(singles, key=lambda r: abs(np.log((r[1] - r[0]) / (b - a))))
            singles.remove((i, j, h))
            out.append(
                (
                    score(a, b),
                    score(i, j),
                    h,
                    (j - i - b + a) * 1000 / rm.SR,
                    (j - i) / (b - a),
                    True,
                    str(k),
                )
            )
    return out


def short_pairs():
    rows = tm.marks()
    assert rows == json.loads((tm.OUT / "windows.json").read_text())

    def take(r):
        x = tm.samples(r)
        p = r["pad"]
        return metrics(rm.ag.band(x), p, p + r["length"], tm.SR)

    return [
        (
            take(a),
            take(b),
            b["h"],
            (b["length"] - a["length"]) * 1000 / tm.SR,
            b["length"] / a["length"],
            a["name"] == b["name"],
            a["name"],
        )
        for a, b in zip(rows[::2], rows[1::2], strict=True)
    ]


def summary(records):
    if not records:
        return {"count": 0}
    a, b, _h, ms, ratio, same, files = zip(*records, strict=True)
    report = {
        "count": len(a),
        "files": len(set(files)),
        "shared": sum(same),
        "within_20": int(np.sum((np.array(ratio) >= 0.8) & (np.array(ratio) <= 1.2))),
        "ms_single_minus_double": list(ms),
        "delta_ms": np.quantile(ms, [0, 0.10, 0.50, 0.90, 1]).tolist(),
    }
    for name in a[0]:
        x = np.array([r[name] for r in a])
        y = np.array([r[name] for r in b])
        report[name] = {
            "hits": rm.rates(x - y) * len(x),
            "both": float(x.mean()),
            "one": float(y.mean()),
        }
    return report


def detailed(r):
    by_file = []
    for f in sorted({q[-1] for q in r}):
        p = [q for q in r if q[-1] == f]
        by_file.append([len(p), summary(p)["weaker"]["hits"]])
    return {
        "all": summary(r),
        "by_single": [summary([q for q in r if q[2] == i]) for i in [0, 1]],
        "close": summary([q for q in r if 0.8 <= q[4] <= 1.2]),
        "within_file": summary([q for q in r if q[5]]),
        "by_two_voice_file": by_file,
    }


def main():
    with rm.Run("0520 Hearing both voices", ["compare"]).stage("compare") as st:
        out = []
        for i, k in enumerate([1, 2, 0]):
            r = long_pairs(k) if k else short_pairs()
            out.append(detailed(r))
            st.update(i + 1, 3)
    report = {
        "sessions": out,
        "passes": all(r["all"]["weaker"]["hits"] >= 0.75 * r["all"]["count"] for r in out),
    }
    (tm.HERE / "results.json").write_text(json.dumps(report, allow_nan=False, indent=1) + "\n")
    return report
