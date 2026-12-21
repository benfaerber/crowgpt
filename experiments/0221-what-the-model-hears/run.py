"""Relative classifier scores under timing-only and content controls."""

import json

import numpy as np
from render import HERE, OUT, save, stats


def analysis(g):
    out = {}
    for k in sorted(g[0]["scores"]):
        if k == "observed":
            continue
        ref = "full" if k == "without" else "observed"
        out[k] = stats([(r["date"], r["scores"][ref], r["scores"][k]) for r in g])
    for j, k in enumerate(["local_max", "local_mean"]):
        out[k] = stats(
            [
                (r["date"], r["local"][2 * j], r["local"][2 * j + 1])
                for r in g
                if "local" in r
            ]
        )
    return out


def main():
    g = json.loads((OUT / "variants.json").read_text())
    out = {}
    for part in [0, 1, "all"]:
        h = g if part == "all" else [r for r in g if r["half"] == part]
        out[str(part)] = analysis(h)
        for k, v in out[str(part)].items():
            if part == 1 and v["n"]:
                print(
                    k,
                    v["n"],
                    v["days"],
                    v["positive"],
                    np.round(v["mean"], 2),
                    np.round(v["difference"], 2),
                    v["tail"],
                )
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
