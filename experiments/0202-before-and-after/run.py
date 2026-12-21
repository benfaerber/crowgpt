"""Re-entry, within-file controls and how long an interval remains at risk."""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0201-independent-overlaps"))
from reading import read, save


def opportunities(rows):
    for r in rows:
        for side, (a, b) in enumerate([(r["x"], r["y"]), (r["y"], r["x"])]):
            k = 1
            for i, t in enumerate(a[1:], 1):
                step = t - a[i - 1]
                if not 30 <= step <= 110:
                    k = 1
                    continue
                k += 1
                if t + 120 > r["end"]:
                    continue
                if any(t - 110 <= u < t + 10 for u in b):
                    continue
                yield {
                    "name": r["name"],
                    "side": side,
                    "position": min(k, 4),
                    "pair": r["birds"],
                    "date": r["date"],
                    "t": t,
                    "cycle": step,
                    "gap": min((u - t for u in b if u > t), default=999),
                    "wait": a[i + 1] - t if i + 1 < len(a) else 999,
                }


def control(q, s):
    return (
        s["pair"] == q["pair"]
        and s["position"] == q["position"]
        and abs(s["cycle"] - q["cycle"]) <= 15
        and q["gap"] <= s["cycle"] - 10
        and min(s["gap"], s["wait"]) > q["gap"]
    )


def analysis(rows):
    g = list(opportunities(rows))
    entries = [r for r in g if r["gap"] < r["wait"] and r["gap"] <= r["cycle"] - 10]
    obs = []
    for r in entries:
        within = [
            s
            for s in g
            if s["name"] == r["name"] and abs(s["t"] - r["t"]) >= 240 and control(r, s)
        ]
        other = [s for s in g if s["date"] != r["date"] and control(r, s)]
        controls = within or other
        q = {
            "name": r["name"],
            "side": r["side"],
            "k": r["position"],
            "e": r["gap"],
            "next_a": r["wait"] <= 120,
            "controls": len(controls),
            "within_file": bool(within),
        }
        if q["next_a"]:
            q["residual_ms"] = 10 * (r["wait"] - r["cycle"])
        if controls:
            q["reference"] = np.mean([s["wait"] <= 120 for s in controls])
            errors = [
                10 * (s["wait"] - s["cycle"]) for s in controls if s["wait"] <= 120
            ]
            if errors:
                q["reference_residual_ms"] = np.mean(errors)
        obs.append(q)
    matched = [r for r in obs if r["controls"]]
    out = {
        "opportunities": len(g),
        "entries": len(obs),
        "continuations": sum(t["next_a"] for t in obs),
        "matched": len(matched),
        "within": sum(t["within_file"] for t in matched),
        "cases": obs,
    }
    if matched:
        out["test_rate"] = np.mean([r["next_a"] for r in matched])
        out["reference_rate"] = np.mean([r["reference"] for r in matched])
    return out


def time_inside(rows):
    # Average differences in all observed, completed intervals using actual
    # occupancy and circular shifts. Re-estimate both denominators every time.
    rng = np.random.default_rng(202)
    y = []
    for r in rows:
        offsets = np.r_[0, rng.integers(0, r["end"], 2000)]
        for a, b in [(r["x"], r["y"]), (r["y"], r["x"])]:
            u = (offsets[:, None] + np.array(b)) % r["end"]
            for j in range(1, len(a) - 1):
                if (
                    min(np.diff(a[j - 1 : j + 2])) < 30
                    or max(np.diff(a[j - 1 : j + 2])) > 110
                ):
                    continue
                x = (a[j + 1] - 2 * a[j] + a[j - 1]) * 10
                y.append((x, ((u > a[j]) & (u < a[j + 1])).any(axis=1)))
    if not y:
        return {}
    v = np.array([x for x, z in y])
    mask = np.stack([z for x, z in y])
    i = mask.sum(0)

    def delta(m):
        return (m.T @ v) / np.maximum(1, m.sum(0))

    valid = (i > 0) & (i < len(y))
    d = delta(mask) - delta(~mask)
    null = d[1:][valid[1:]]
    out = {"eligible": len(y), "overlapped": int(i[0])}
    if valid[0] and len(null):
        out.update(
            raw_ms=d[0],
            shifted_ms=np.percentile(null, [2.5, 50, 97.5]).tolist(),
            tail=(1 + int((null >= d[0]).sum())) / (1 + len(null)),
        )
    return out


def count(t, end):
    first = [t[0]]
    for u in t[1:]:
        if u - first[-1] > 110:
            break
        first.append(u)
    return len(first) if end - first[-1] >= 120 else None


def counts(rows):
    items = []
    for r in rows:
        a, b = (count(t, r["end"]) for t in [r["x"], r["y"]])
        if a and b:
            items.append((r["birds"], r["date"], a, b))
    z = []
    for pair, d, a, b in items:
        ref = [int(a == k) for p, q, h, k in items if p == pair and d != q]
        if ref:
            z.append([int(a == b), np.mean(ref)])
    return {
        "complete": len(items),
        "comparable": len(z),
        "matched": np.mean(z, 0).tolist() if z else None,
    }


def main():
    out = {}
    for level, q in [("clear", "C"), ("all", "CW")]:
        rows = [r for r in read() if r["kind"] == "real" and r["quality"] in q]
        x = analysis(rows)
        out[level] = {"entries": x, "time": time_inside(rows), "count": counts(rows)}
        print(
            level,
            {k: v for k, v in x.items() if k != "cases"},
            out[level]["time"],
            out[level]["count"],
        )
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
