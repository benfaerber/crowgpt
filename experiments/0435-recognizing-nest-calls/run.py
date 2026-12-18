import json

import nest_comparison as nc


def main():
    job = nc.Run("0435 Same female nest call comparisons", ["match", "refit", "controls"])
    with job.stage("match"):
        d = nc.marks()
    with job.stage("refit") as st:
        r = {"voice": nc.shuffle(d, st)}
        v = r["voice"]
        print(v)
    with job.stage("controls"):
        cache = {}

        def score(**opts):
            return nc.describe(nc.transfer(d, cache=cache, **opts))

        for k in nc.METHODS:
            if k != "voice":
                r[k] = score(method=k)
        for k in ("duration", "level", "channel", "all", "isolation"):
            r[k + "_gate"] = score(gate=k)
        for side in ("train", "test"):
            for tag in ("extra", "expanded"):
                r[side + "_" + tag] = score(**{side: tag})
        r["passes"] = (
            v["p"] <= 0.05
            and v["pooled"]["score"] >= 0.75
            and all(v[k]["n"] >= 3 and v[k]["score"] > 0.5 for k in ("2020", "2022"))
        )
        (nc.HERE / "results.json").write_text(json.dumps(r, indent=1, allow_nan=False) + "\n")
        for k, x in r.items():
            if k != "passes":
                print(
                    k,
                    *(round(x[o].get("score", 0), 4) for o in ("2020", "2022", "pooled")),
                    x["pooled"]["n"],
                    x["pooled"].get("pairs"),
                )


if __name__ == "__main__":
    main()
