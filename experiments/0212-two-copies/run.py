"""Report double assignments separately for real and single-direction audio."""

import json

from copies import HERE, OUT, save


def summary(rows):
    out = {}
    for tag in ["live", "fixed", "old"]:
        g = [t for t in rows if tag in t]
        z = [t[tag] for t in g]
        if not z:
            continue
        out[tag] = {
            "n": len(z),
            "files": len({r["id"] for r in g}),
            "contributors": len({r["who"] for r in g}),
            "calls": sum(x["n"] for x in z),
            "hit": sum(x["hit"] for x in z),
            "both": sum(x["both"] for x in z),
            "sequence": sum(x["either"] for x in z),
            "double": sum(x["twice"] for x in z),
            "people_double": len({r["who"] for r in g if r[tag]["twice"]}),
        }
    return out


def main():
    data = json.loads((OUT / "copies.json").read_text())
    result = {}
    for name in ["series", "clean", "isolated"]:
        rows = [
            r for r in data if r["kind"] == name or (name == "clean" and r.get("clean"))
        ]
        for part in [0, 1, "all"]:
            g = rows if part == "all" else [r for r in rows if r["half"] == part]
            res = summary(g)
            result[name + str(part)] = res
            print(
                name,
                part,
                [
                    (k, v["n"], v["sequence"], v["double"], v["people_double"])
                    for k, v in res.items()
                ],
            )
    save(HERE / "results.json", result)


if __name__ == "__main__":
    main()
