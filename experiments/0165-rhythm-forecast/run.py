"""Forecast the first inter-onset interval in a different train."""

import json
import pickle

import numpy as np
from model import HERE, assess, consecutive, groups, load, predict, scan, scores


def rows(files, minimum):
    series = []
    for f in files:
        if not any(
            min(x["n"], y["n"]) >= minimum and consecutive(x, y)
            for x, y in zip(f["series"], f["series"][1:])
        ):
            continue
        parent = (
            scan.OUT
            if f["group"] in ("test", "train")
            else scan.OUT.parent / "0141-caw-timing"
        )
        name = (
            str(f["rid"])
            if parent == scan.OUT
            else ("video-" if f["group"] == "video" else "m4a-") + str(f["rid"])
        )
        env = pickle.loads((parent / f"{name}.pkl").read_bytes())["env"]
        for x, y in zip(f["series"], f["series"][1:]):
            if min(x["n"], y["n"]) < minimum or not consecutive(x, y):
                continue
            a = y["a"][0]
            # Support through 202 ms. Minimum inter-onset interval is 230 ms.
            early = env[a : a + 16].astype(float)
            u = np.diff(x["a"]) * 10
            series.append(
                {
                    "who": f["who"],
                    "rid": f["rid"],
                    "target": 10 * (y["a"][1] - a),
                    "previous": u[0],
                    "finish": u[-1],
                    "center": np.median(u),
                    "width": y["w6"][0] * 10,
                    "dur": (y["b"][0] - a) * 10,
                    "olddur": (x["b"][0] - x["a"][0]) * 10,
                    "oldwidth": x["w6"][0] * 10,
                    "oldgap": (x["a"][1] - x["b"][0]) * 10,
                    "early": early[-4:].mean() - early.max(),
                    "peak": early.argmax() * 10,
                    "near": 10 * (early >= early.max() - 6).sum(),
                    "clean": x["clean"] and y["clean"],
                }
            )
    return series


def forecast(train, test):
    models = {
        "constant": [],
        "duration": ["dur"],
        "width": ["width"],
        "clock": ["previous"],
        "center": ["center"],
        "early": ["early", "near", "peak"],
        "prefix": ["previous", "early", "near", "peak"],
        "both": ["previous", "dur"],
        "change": ["previous", "dur", "olddur"],
        "all": ["previous", "center", "dur", "width", "olddur", "oldwidth"],
    }
    coefs = {}
    pred = {}
    for k, fields in models.items():
        pred[k], coefs[k] = predict(train, test, fields)
    from model import fit, weights

    delay = float(
        fit(
            np.empty((len(train), 0)),
            np.array([r["target"] - r["dur"] for r in train]),
            weights(train),
        )[0]
    )
    pred["wait"] = np.array([r["dur"] + delay for r in test])
    pred["copy"] = np.array([r["previous"] for r in test])
    pred["last"] = np.array([r["finish"] for r in test])
    pred["copy_wait"] = np.array([r["dur"] + r["oldgap"] for r in test])
    out = scores(test, pred, "clock")
    y = np.array([r["target"] for r in test])
    for a, b in [
        ("constant", "width"),
        ("duration", "change"),
        ("wait", "change"),
        ("copy", "change"),
        ("constant", "change"),
    ]:
        out[a + "_vs_" + b] = assess(
            test, (abs(pred[a] - y) - abs(pred[b] - y))[:, None]
        )["delta"]
    return {"coefs": coefs, "delay": delay, "models": out}


if __name__ == "__main__":
    data = dict(groups(load()))
    out = {}
    with scan.Run("0165 anticipated second onset", ["predict"]).stage(
        "predict"
    ) as stage:
        for m in [4, 3]:
            train = rows(data["train"], m)
            for tag in [
                "test",
                "clean",
                "common-raven",
                "recovered",
                "video",
                "hooded-crow",
                "carrion-crow",
            ]:
                test = rows(data["test" if tag == "clean" else tag], m)
                if tag == "clean":
                    test = [r for r in test if r["clean"]]
                if not test:
                    continue
                f = forecast(train, test)
                out[f"{tag}{m}"] = f
                v = f["models"]
                if m == 4 and tag == "test":
                    for k, r in v.items():
                        print(
                            k,
                            np.round(
                                r["means"][:3] + r["delta"]
                                if isinstance(r, dict)
                                else r,
                                3,
                            ),
                        )
                    print("coef", f["coefs"]["change"])
                else:
                    print(tag, m, len(test), np.round(v["change"]["delta"], 1))
            stage.update(5 - m, 2)
    (HERE / "results.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n"
    )
