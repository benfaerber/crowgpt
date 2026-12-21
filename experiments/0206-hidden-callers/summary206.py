"""Coverage, phase and onset agreement for stereo replay."""

import numpy as np


def assessment(g, label):
    pairs = [t for t in g if t[label]["central"] is not None]

    def p(z):
        return [t[label] for t in z]

    h = p(g)
    hsum = sum(t["hit"] for t in h)
    out = {
        "all": len(g),
        "recall": hsum / sum(t["n"] for t in h),
        "precision": hsum / max(sum(t["out"] for t in h), 1),
        "exact": sum(t["exact"] for t in h),
        "both": sum(t["two"] for t in h),
        "paired": len(pairs),
        "phase_coverage": [
            sum(t["central"] is not None for t in p(g[i::6])) for i in range(6)
        ],
    }
    av = lambda x: float(np.mean(x)) if x else None
    out["input_found"] = av([t["central"] for t in pairs if t["central"] is not None])
    out["found"] = av([t["central"] for t in p(pairs)])
    out["exact_coverage"] = [sum(t["exact"] for t in p(g[i::6])) for i in range(6)]
    return out


def evaluate(data, labels):
    g = [t for r in data for t in r["trials"]]
    return dict(
        files=len(data),
        contributors=len({r["who"] for r in data}),
        eligible=sum(t["central"] is not None for t in g),
        central=np.mean([t["central"] for t in g if t["central"] is not None]),
        **{k: assessment(g, k) for k in labels},
    )
