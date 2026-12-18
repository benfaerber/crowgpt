"""Audit directed links for known partners."""

import json

import directions as f


def evaluate():
    out = {}
    for k, g, v in f.flocks():
        r = f.audit(g, v)
        print(k, r["flags"], r["rank"])
        out[k] = r
    files, repeated = f.seg.inventory()
    out["short"] = {
        k: {"reused": k in repeated, "sides": f.dyad(f.seg.GROUP.names, {k: x})}
        for k, x in files.items()
    }
    print([(k, [z["n"] for z in v["sides"]]) for k, v in out["short"].items()])
    return out


if __name__ == "__main__":
    (f.HERE / "results.json").write_text(json.dumps(evaluate(), indent=2, allow_nan=False) + "\n")
