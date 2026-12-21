import numpy as np
from identity import HERE, before, classify, match, original, pair, rhythm, save


def main():
    rows = [r for r in original() if rhythm(r) is not None]
    feat = {r["id"]: rhythm(r) | {"voice": r["voice"], "quiet": r["bg"]} for r in rows}
    train = [r for r in pair(rows) if before(r)]
    test = [r for r in pair(rows) if not before(r)]
    scales = {
        k: np.maximum(np.std([feat[r["id"]][k] for r in train], 0), 1e-8)
        for k in feat[rows[0]["id"]]
        if k != "shape"
    }
    scales["shape"] = 1.0
    out = {
        name: match(rows, feat, scales, d) for name, d in [("all", None), ("month", 31)]
    }
    out["later"] = classify(
        train, test, feat, {k: [k] for k in scales if k != "shape"}
    )[0]
    for key in ["all", "month"]:
        s = out[key]
        print(
            key,
            s["birds"],
            s["queries"],
            {k: np.round(v, 3).tolist() for k, v in s["results"].items()},
        )
    print({k: round(v["accuracy"][0], 3) for k, v in out["later"]["scores"].items()})
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
