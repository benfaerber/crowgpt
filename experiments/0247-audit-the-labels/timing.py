"""Where do scores and energy actually peak around the original timestamp?"""

import sys

import numpy as np
from decode_check import HERE, SHIFTS, cached, data
from neighborhood import read

sys.path.insert(0, str(HERE.parent / "0245-second-gesture-model"))
from twodecks import decks, display_model

# isort: split
from marked import by, save
from paired import bootstrap
from voice_transfer import unit


def fold(r):
    return int(r["rec"], 16) % 5


def panel():
    g, _ = data()
    seq = cached()
    extra = read()
    out = []
    for n, h in by(g, "id").items():
        all_t = seq[n][0] | extra[n]
        for r in h:
            a = r["start"]
            if any(a + s not in all_t for s in SHIFTS):
                continue
            cells = [all_t[a + s] for s in SHIFTS]
            out.append(
                r
                | {
                    "mixed": bool(seq[n][1]),
                    "alone": not any(0 < abs(z["start"] - a) <= 5 for z in h),
                    "vec": np.stack([v["x"] for v in cells]),
                    "level": np.array([v["level"] for v in cells]),
                }
            )
    m = dict(zip(("first", "second"), map(display_model, decks()), strict=True))
    for k in range(5):
        tr = [r for r in g if fold(r) != k]
        te = [r for r in out if fold(r) == k]
        assert not set(by(tr, "rec")) & set(by(te, "rec"))
        fits = m | {"reviewed": unit(tr, "x"), "any": unit(tr, "x", "crow")}
        x = np.vstack([r["vec"] for r in te])
        for name, model in fits.items():
            z = model.decision_function(x).reshape(len(te), len(SHIFTS))
            for r, v in zip(te, z, strict=True):
                r[name] = v
    return out


def stats(g):
    if not g:
        return {"n": 0}
    who = by(g, "rec")
    out = {"n": len(g), "files": len(by(g, "id")), "recordists": len(who)}
    for field in ["first", "second", "reviewed", "any", "level"]:
        y = np.stack(
            [
                np.mean(
                    [np.mean([r[field] for r in v], 0) for v in by(h, "id").values()], 0
                )
                for h in who.values()
            ]
        )
        d = y[:, 5] - np.delete(y, 5, axis=1).mean(1)
        p = y[:, 5] - y[:, 7]
        out[field] = {
            "means": y.mean(0),
            "best_delay": np.argmax(y.mean(0)) - 5,
            "minus_other": d.mean(),
            "ci": bootstrap(d),
            "minus_plus2": p.mean(),
            "ci_plus2": bootstrap(p),
            "positive": sum(d > 0),
        }
    return out


def main():
    g = panel()
    out = {"shifts": list(SHIFTS), "eligible": len(g)}
    z = [r for r in g if not r["mixed"]]
    for name, h in [
        ("all", g),
        ("fresh", z),
        ("isolated", [r for r in z if r["alone"]]),
    ]:
        out[name] = {}
        for typ, q in [
            ("beg", [r for r in h if r["beg"]]),
            ("crow", [r for r in h if r["crow"] and not r["beg"]]),
            ("none", [r for r in h if not r["crow"]]),
        ]:
            a = stats(q)
            out[name][typ] = a
            print(
                name,
                typ,
                a["n"],
                a.get("recordists"),
                [
                    (
                        n,
                        int(v["best_delay"]),
                        round(v["minus_plus2"], 4),
                        np.round(v["ci_plus2"], 4),
                    )
                    for n, v in a.items()
                    if isinstance(v, dict)
                ],
            )
    save(HERE / "timing.json", out)


if __name__ == "__main__":
    main()
