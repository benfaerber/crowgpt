"""Summarize the recovered and input phase distributions separately."""

import json

import numpy as np
from mixture import HERE, OUT, save


def stats(items):
    if not items:
        return {"n": 0}
    a = np.array([[x["central"], x["gap"], x["consecutive"] >= 3] for x in items])
    return {
        "n": len(a),
        "central": a[:, 0].mean(),
        "gap_ms": a[:, 1].mean(),
        "three": a[:, 2].mean(),
    }


def analyze(g, mode):
    out = {"n": len(g), "counts": sum(bool(w[mode]) for w in g)}
    out["found"] = stats([m for w in g for m in w[mode]])
    out["input_found"] = stats([w["truth"] for w in g if w[mode] and w["truth"]])
    out["found_without_eligible_inputs"] = sum(
        1 for w in g if w[mode] and not w["truth"]
    )
    out["yield"] = [
        {"n": len(h), "found": sum(bool(m[mode]) for m in h)}
        for h in [[w for w in g if int(4 * w["phase"]) == k] for k in range(4)]
    ]
    return out


def main():
    data = json.loads((OUT / "controls.json").read_text())
    g = [m for r in data for m in r["shifts"]]
    out = {
        "n": len(data),
        "trials": len(g),
        "solo": stats([v for r in data for v in r["alone"]]),
        "inputs": stats([m["truth"] for m in g if m["truth"]]),
        "solo_files": sum(bool(r["alone"]) for r in data),
    }
    for mode in ["natural", "pan"]:
        out[mode] = analyze(g, mode)
        out[mode + "_balanced"] = analyze(
            [m for r in data if r["gain"] == 0 for m in r["shifts"]], mode
        )
    print(out["inputs"], out["solo"])
    for name in ["natural", "pan"]:
        print(name, out[name])
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
