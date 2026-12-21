"""Quantify whether selecting and remeasuring unchanged sources produces a delay."""

import json

import numpy as np
from overlay import HERE, OUT, save
from turns import estimates, groups

CLOCKS = ["onset", "center", "peak", "end"]


def eligible(r, mode="both"):
    a, b = r["entry"], r["control"]
    if not (a["status"] == b["status"] == "ok"):
        return False
    if mode == "both":
        return True
    return (
        a["valid"]
        and b["valid"]
        and abs(a["pace"] - b["pace"]) <= 15
        and abs(a["level"] - b["level"]) <= 6
    )


def paired(data, field="error"):
    z = [t for t in data if field in t["entry"] and field in t["control"]]
    out = {"n": len(z)}
    if not z:
        return out

    def stats(rows, func, keys):
        samples = groups(
            [t | {"refs": [1]} for t in rows],
            lambda t: np.stack([func(t[k]) for k in ["entry", "control"]]),
        )
        return estimates(samples, keys)

    out["residuals"] = stats(z, lambda v: v[field], CLOCKS)
    out["times"] = stats(
        z,
        lambda v: 10 * np.array([v[k] for k in ["earlier", "cur", "next", "width"]]),
        ["earlier", "cur", "next", "width"],
    )
    return out


def evaluate(rows):
    result = {"n": len(rows), "people": len({r["who"] for r in rows})}
    for tag in ["entry", "control"]:
        ok = [r[tag] for r in rows if r[tag]["status"] == "ok"]
        result[tag] = {
            "found": len(ok),
            "continued": sum(r["go"] for r in ok),
            "valid": sum(r["valid"] for r in ok),
            "detected_and_continued": sum(r["go"] and r["valid"] for r in ok),
        }
    for mode in ["both", "matched"]:
        g = [t for t in rows if eligible(t, mode)]
        v = {
            "n": len(g),
            "continued": [sum(t[key]["go"] for t in g) for key in ["entry", "control"]],
        }
        if g and g[0]["truth"]:
            v["recovered"] = paired(g)
            v["all_detected"] = paired(g, "raw_error")
            for test in [True, False]:
                v["at_beat" if test else "before_beat"] = paired(
                    [t for t in g if t["entry"]["covered"] == test]
                )
        result[mode] = v
    return result


def main():
    data = json.loads((OUT / "mixtures.json").read_text())
    out = {}
    for pan in [False, True]:
        name = "pan" if pan else "natural"
        for go in [True, False]:
            g = [t for t in data if t["pan"] == pan and bool(t["truth"]) == go]
            z = out[name + ("_go" if go else "_end")] = evaluate(g)
            print(name, go, z["n"], z["entry"], z["control"])
            for key in ["both", "matched"]:
                a = z[key]
                print(key, a["n"], a["continued"])
                for idx in (
                    ["recovered", "all_detected", "at_beat", "before_beat"]
                    if go
                    else []
                ):
                    if not a.get(idx, {}).get("n"):
                        continue
                    print(
                        idx,
                        a[idx]["n"],
                        [round(x["diff"][0], 1) for x in a[idx]["residuals"].values()],
                        [round(x["diff"][0], 1) for x in a[idx]["times"].values()],
                    )
        g = [t for t in data if t["pan"] == pan]
        out[name + "_apparent"] = {
            tag: np.mean(
                [
                    t[tag]["go"]
                    for t in g
                    if t[tag]["status"] == "ok" and t[tag]["valid"]
                ]
            )
            for tag in ["entry", "control"]
        }
        print("apparent", out[name + "_apparent"])
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
