"""Test an onset template learned from one species and partition."""

import numpy as np
from rhythm import HERE, aggregate, all_files, intervals, pulses, runs, save, weights


def tempo(rows, clock="a"):
    x = np.array([intervals(r, clock)[:5] for _, r in rows])
    return x, x / x.mean(axis=1, keepdims=True)


def compare(rows, ms, prop, clock="a", detail=False):
    if not rows:
        return {}
    x, z = tempo(rows, clock)
    values = {f"ms{i + 1}": x[:, i] for i in range(5)}
    values.update({f"rel{i + 1}": z[:, i] for i in range(5)})
    for name in ["online", "frozen"]:
        pred = {k: [] for k in ["flat", "repeat", "additive", "proportional"]}
        start = 1 if name == "online" else 2
        for j in range(start, 5):
            n = j if name == "online" else 2
            m = x[:, :n].mean(1)
            pred["flat"].append(m)
            pred["repeat"].append(x[:, n - 1])
            pred["additive"].append(m + ms[j] - ms[:n].mean())
            pred["proportional"].append(m * prop[j] / prop[:n].mean())
        e = {k: abs(x[:, start:] - np.array(v).T).mean(1) for k, v in pred.items()}
        for k, v in e.items():
            values[name + "_" + k] = v
        for k in ["additive", "proportional"]:
            values[name + "_gain_" + k] = e["flat"] - e[k]
        values[name + "_prop_over_add"] = e["additive"] - e["proportional"]
    return aggregate(rows, values, detail=detail)


def main():
    files = all_files()
    train = runs(files["train"], 6)
    x, z = tempo(train)
    ms, prop = [weights(train) @ a for a in [x, z]]
    out = {"trains": len(train), "absolute": ms.tolist(), "relative": prop.tolist()}
    print("template", len(train), ms, prop)
    for tag in [
        "test",
        "raven",
        "others",
        "beyond",
        "video",
        "recovered",
        "pulse_test",
        "pulse_raven",
    ]:
        data = files[tag] if tag in files else list(pulses(tag[6:]))
        for name, clock, clean in [
            ("main", "a", False),
            ("clean", "a", True),
            ("mid", "mid", False),
            ("rise", "rise", False),
        ]:
            if name != "main" and tag not in ["test", "raven", "beyond"]:
                continue
            rows = runs(data, 6, clean=clean, people=5)
            key = tag + "_" + name
            out[key] = compare(
                rows, ms, prop, clock, tag == "beyond" and name == "main"
            )
            if rows:
                s = out[key]["estimates"]
                print(
                    key,
                    len(rows),
                    *[
                        np.round(s[q], 2)
                        for q in [
                            "online_gain_proportional",
                            "online_prop_over_add",
                            "frozen_gain_proportional",
                        ]
                    ],
                )
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
