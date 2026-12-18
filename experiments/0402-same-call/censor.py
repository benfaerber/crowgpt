"""After scoring, apply equal-width time exclusions to both groups of stimuli."""

import json

import numpy as np
import repetition as r


def count(d, width):
    bins = np.column_stack([d["day"], d["time"] // 600_000_000])
    _, ix = np.unique(bins, axis=0, return_inverse=True)
    totals = []
    for j in np.unique(ix):
        yes = (ix == j) & d["old"]
        no = (ix == j) & ~d["old"]
        if not yes.any() or not no.any():
            continue
        x = d["first_lag"][yes]
        y = d["next_lag"]
        # Responded on original: discard if near this stimulus's original reply.
        # No such original reply: average over all proxy slots in the same block.
        a = (d["new"][yes] & (abs(x - y[yes]) > width)).mean()
        b = (d["new"][no, None] & (abs(y[no, None] - x[None, :]) > width)).mean()
        weight = yes.sum() * no.sum() / (yes.sum() + no.sum())
        totals.append((a, b, weight))
    if not totals:
        return {}
    high, low, weight = np.asarray(totals).T
    return {"gain": float(np.average(high - low, weights=weight))}


def run():
    data, _, labels = r.inputs()
    out = {}
    for guard in (0, 20, 50, 100):
        width = guard * 1000 if guard else -1
        rows = {s: count(d, width) for s, d in data.items() if not labels[s][2]}
        out[str(guard)] = r.together({s: v for s, v in rows.items() if v}, labels)
    initial = json.loads((r.HERE / "results.json").read_text())
    np.testing.assert_allclose(
        out["0"]["source"]["differences"], initial["primary"]["source"]["differences"]
    )
    return out


if __name__ == "__main__":
    results = run()
    (r.HERE / "censor.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
    for k, z in results.items():
        print(
            k,
            [
                (name, round(t["mean"], 4), t["positive"], round(t["p"], 4))
                for name, t in z.items()
                if name != "ids"
            ],
        )
