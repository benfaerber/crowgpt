"""Select candidate exchanges from two masked streams. All times in 10 ms."""

import json
import sys

import numpy as np
from spatial import HERE, OUT
from timing import classify, compare


def trains(s):
    groups = []
    for event in s["spans"]:
        a, _b, _p, _h, purity = event
        if purity < -3.5:
            continue
        if not groups or a - groups[-1][-1][0] > 112:
            groups.append([])
        groups[-1].append(event)
    return groups


def valid(group, anchors, det):
    intervals = np.diff([a[0] for a in group])
    if min(intervals) < 24 or max(intervals) > min(intervals) * 1.7:
        return False
    if any(
        not (11 <= b - a <= 78)
        or not any(t * 100 <= p < u * 100 and c >= 0.3 for t, u, c in det)
        for a, b, p, h, q in group
    ):
        return False
    if np.ptp([a[3] for a in group]) > 12:
        return False
    return sum(any(a <= k < b for k in anchors) for a, b, *_ in group) >= 2


def candidates(r):
    streams = r["streams"]
    for idx in [0, 1]:
        left, right = streams[idx], streams[1 - idx]
        first, second = trains(left), trains(right)
        for i, g in enumerate(first):
            if len(g) < 3 or not valid(g, left["anchors"], r["det"]):
                continue
            a = [x[0] for x in g]
            end = g[-1][1]
            if a[0] < 60 or (i and a[0] - first[i - 1][-1][1] < 80):
                continue
            replies = [h for h in second if h[-1][1] > a[0] - 80]
            if not replies:
                continue
            h = replies[0]
            b = h[0][0]
            if (
                b <= a[1]
                or b > end + 200
                or len(h) < 2
                or not valid(h, right["anchors"], r["det"])
            ):
                continue
            if i + 1 < len(first) and first[i + 1][0][0] <= b:
                continue
            yield {
                "id": r["id"],
                "who": r["who"],
                "idx": idx,
                "a": a,
                "b": b,
                "n": len(a),
                "end": end,
                "pace": a[1] - a[0],
                "gap": b - end,
                "timing": classify(a[-1], end, b),
                "g": g,
                "h": h,
                "leak": max(s["leak"] for s in streams),
            }


def main(half):
    from collections import Counter

    d = json.loads((OUT / f"split{half}.json").read_text())
    rows = [c for r in d["rows"] for c in candidates(r)]
    (OUT / f"entries{half}.json").write_text(json.dumps(rows))
    out = {
        "status": d["status"],
        "separated": len(d["rows"]),
        "candidates": len(rows),
        "recordists": len({c["who"] for c in rows}),
        "files": len({c["id"] for c in rows}),
        "timing": Counter(c["timing"] for c in rows),
        "counts": Counter(c["n"] for c in rows),
        "within_count": compare(rows, "who"),
    }
    print(out)
    (HERE / f"part{half}.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main(int(sys.argv[1]))
