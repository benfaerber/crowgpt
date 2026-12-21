import numpy as np
from timers import HERE, MAIN, OUT, build, concise, data, save, variants


def report(tag, results):
    for label, m in results.items():
        if not m.get("stats"):
            continue
        print(
            tag,
            label,
            m["n"],
            m["contributors"],
            round(m["median"]),
            {
                k: np.round(v["diff"]).tolist()
                for k, v in m["stats"].items()
                if k in ["onset", "peak", "end"]
            },
        )


def main():
    rows = data()
    main = build(rows)
    OUT.mkdir(exist_ok=True, parents=True)
    save(OUT / "trials.json", main)
    out = {}
    for tag, g in [
        ("american", [m for m in main if m["species"] == MAIN]),
        ("other", [m for m in main if m["species"] != MAIN]),
        ("pooled", main),
    ]:
        v = variants(g)
        report(tag, v)
        out[tag] = v
    out["checks"] = {
        key: concise(build(rows, **opt))
        for key, opt in [
            ("pace80", {"pace": 8}),
            ("pace50", {"pace": 5}),
            ("strict", {"quality": -2}),
            ("strong", {"coverage": 0.5}),
            ("quiet", {"quiet": True}),
            ("any_position", {"ordinal": False}),
        ]
    }
    report("checks", out["checks"])
    out["species"] = {
        sp: concise([m for m in main if m["species"] == sp])
        for sp in sorted({r["species"] for r in main})
    }
    report("species", out["species"])
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
