"""Could near pairs be the same sound posted twice? An own search through every near pair."""

import json

import numpy as np
from rebuild import FOLDER, NearFar, Recordings, Sample


def best_match(a, b, shortest=200):
    """Highest correlation of the shorter loudness trace (10 s at most) anywhere along the longer one."""
    a, b = (np.asarray(v, float)[::4] for v in sorted((a, b), key=len))
    a = a[:250]
    n = len(a)
    if n < shortest // 4 or len(b) < n:
        return 0.0
    windows = np.lib.stride_tricks.sliding_window_view(b, n)
    a = (a - a.mean()) / (a.std() + 1e-9)
    spread = windows.std(1)
    return float(np.max((windows @ a - windows.mean(1) * a.sum()) / (n * np.maximum(spread, 0.5))))


s = Sample("both", recordings=Recordings(), twins=False)
c = NearFar(s)
trace = [s.cut[r["id"]]["trace"] for r in s.rows]
match = {}
for a, b in c.pairs:
    if a < b:
        match[a, b] = max(best_match(trace[i], trace[j]) for i in s.members[a] for j in s.members[b])
values = np.array(list(match.values()))
out = {"near_node_pairs": len(values), "over_0.9": int((values > 0.9).sum()), "over_0.8": int((values > 0.8).sum()), "over_0.7": int((values > 0.7).sum())}
for limit in (0.8, 0.7):
    d = NearFar(s, pair_ok=lambda a, b: match[min(a, b), max(a, b)] <= limit)
    out[f"estimate_without_pairs_over_{limit}"] = d.interval(d.each(s.z).mean(1))
out["estimate_all_pairs"] = c.interval(c.each(s.z).mean(1))
print(json.dumps(out, indent=1))
(FOLDER / "audit" / "copies.json").write_text(json.dumps(out, indent=1) + "\n")
