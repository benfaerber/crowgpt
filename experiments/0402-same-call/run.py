import json

import numpy as np
import repetition as r


def run():
    data, leak, labels = r.inputs()
    checks = {
        "primary": {},
        "isolated": {"isolated": True},
        "no_near": {"drop": True},
        "accurate": {"precise": True},
        "brief": {"seconds": 120},
        "long": {"seconds": 1800},
        "one_block": {"seconds": None},
        "match_duration": {"length": True},
    }
    out = {name: r.results(data, False, labels, **opts) for name, opts in checks.items()}
    out["same_listener"] = r.results(data, True, labels)
    hist, same, outer = zip(*leak.values(), strict=True)
    out["diagnosis"] = {
        "histogram_20ms": np.sum(hist, axis=0).tolist(),
        "near_duration_difference": float(np.median(np.concatenate(same))),
        "other_duration_difference": float(np.median(np.concatenate(outer))),
        "histogram_by_replay": {k: z[0].tolist() for k, z in leak.items()},
    }
    return out


if __name__ == "__main__":
    out = run()
    (r.HERE / "results.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    for k, v in out.items():
        if k == "diagnosis":
            print({p: q for p, q in v.items() if not p.startswith("histogram_by")})
        else:
            print(k, v["n"], v["used"], v["blocks"], v["old"], v["new"], v["both"])
            print(
                [
                    (z, v[z]["n"], round(v[z].get("mean", 0), 4), v[z].get("positive"), v[z].get("p"))
                    for z in ("source", "recipient", "disjoint")
                ]
            )
