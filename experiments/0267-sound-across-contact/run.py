"""Fixed, uploader-weighted check of the change in power over two visual edges."""

import numpy as np
from sound import HERE, KEEP, OUT, annotations, delta

# isort: split
from profiles import by, paired_stats, save


def means(g, key):
    return np.stack(
        [
            np.mean(
                [
                    np.mean([p[key] for p in rows], axis=0)
                    for rows in by(v, "key").values()
                ],
                axis=0,
            )
            for v in by(g, "uploader").values()
        ]
    )


def report(g, fields, primary=False):
    z = {
        "events": len(g),
        "clips": len(by(g, "key")),
        "uploaders": len(by(g, "uploader")),
    }
    if not g:
        return z
    for field in fields:
        x = means(g, field)
        z[field] = {
            name: paired_stats(a, primary and name == "level" and field == "joint")
            for name, a in zip(KEEP, x.T, strict=True)
        }
    if primary:
        test = z["joint"]["level"]
        z["meets_rule"] = bool(
            z["uploaders"] >= 8
            and z["entry"]["level"]["mean"] > 0
            and z["withdrawal"]["level"]["mean"] < 0
            and test["p"] < 0.05
        )
    return z


def edges(rows, move=0.0):
    out = []
    for q in rows:
        r = q["r"]
        a, b = q["on"] + move, q["off"] + move
        if a - 0.35 < q["lo"] - 1e-6 or b + 0.35 > q["hi"] + 1e-6:
            continue
        v, w = delta(r, a), delta(r, b)
        if v is not None and w is not None:
            out.append(q | {"entry": v, "withdrawal": w, "joint": (v - w) / 2})
    return out


def summarize(rows, move=0.0, primary=False):
    return report(edges(rows, move), ["entry", "withdrawal", "joint"], primary)


def fixed(rows, margin=0):
    pairs = []
    for q in edges(rows):
        r = q["r"]
        t = q["on"] + 0.75
        if abs(t - q["off"]) < margin or t + 0.35 > q["hi"] + 1e-6:
            continue
        alt = delta(r, t)
        if alt is not None:
            pairs.append(
                q
                | {
                    "observed_drop": -q["withdrawal"],
                    "fixed_drop": -alt,
                    "extra": alt - q["withdrawal"],
                }
            )
    return report(pairs, ["observed_drop", "fixed_drop", "extra"])


def analyze(h, counts):
    g = [q for q in h if q["grade"] == "I"]
    assert (
        len(g)
        == counts["eligible_joins"] - counts["constant_joins"] - counts["window_lost"]
    )
    z = {"counts": counts, "primary": summarize(g, primary=True)}
    assert z["primary"]["events"] == len(g)
    for k in ["kind", "deck"]:
        z[k] = {code: summarize(v) for code, v in by(g, k).items()}
    z["delay"] = {
        str(i): summarize(g, i) for i in (-0.5, -0.25, -0.125, 0.125, 0.25, 0.5)
    }
    z["fixed_750"] = fixed(g)
    z["fixed_750_different"] = fixed(g, 0.20)
    z["objects"] = summarize([q for q in g if q["item"]])
    z["timing"] = summarize([q for q in g if q["r"]["clean"]])
    z["isolated"] = summarize([q for q in g if q["gap"] > 0.35])
    z["long"] = summarize([q for q in g if q["off"] - q["on"] >= 0.375])
    z["long_isolated"] = summarize(
        [q for q in g if q["off"] - q["on"] >= 0.375 and q["gap"] > 0.35]
    )
    z["ambiguous"] = {k: summarize([q for q in h if q["grade"] == k]) for k in "TO"}
    z["ambiguous_same_clips"] = summarize(
        [q for q in h if q["grade"] != "I" and q["key"] in by(g, "key")]
    )
    z["signals_both_directions"] = sum(
        (q["entry"][0] > 0 and q["withdrawal"][0] < 0) for q in edges(g)
    )
    return z


def main():
    h, count = annotations()
    z = analyze(h, count)
    save(
        OUT / "per-event.json",
        [
            {
                k: q[k]
                for k in (
                    "kind",
                    "seqs",
                    "grade",
                    "on",
                    "off",
                    "entry",
                    "withdrawal",
                    "joint",
                )
            }
            for q in edges(h)
        ],
    )
    save(HERE / "results.json", z)
    a = z["primary"]
    print(count, a["events"], a["uploaders"], a.get("meets_rule"))
    for k in ("entry", "withdrawal", "joint"):
        print(k, a[k]["level"])


if __name__ == "__main__":
    main()
