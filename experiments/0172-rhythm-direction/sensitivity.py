"""Check dominance by abundant species or repeated sampling of one contributor."""

import hashlib
from collections import defaultdict

from run import HERE, evaluate, json, load, pickle, scan


def main():
    orig = [r for r in load() if r["group"] != "video"]
    fresh = pickle.loads(
        (scan.DATA / "experiments/0170-fresh-recordings/blocks.pkl").read_bytes()
    )
    pooled = orig + [r for r in fresh if r["group"] == "new"]
    out = {}
    for n, trim in [(4, 0), (6, 1)]:
        for tag, rows in [
            ("all", pooled),
            (
                "exclude_two",
                [f for f in pooled if f["species"] not in [scan.MAIN, "common-raven"]],
            ),
        ]:
            selected = defaultdict(list)
            for f in rows:
                for x in f["series"]:
                    if x["n"] >= n:
                        selected[f["species"], f["who"]].append((f, x))

            def key(pair):
                f, x = pair
                return hashlib.sha256(f"172|{f['rid']}|{x['a'][0]}".encode()).digest()

            sub = [
                f | {"series": [x]}
                for v in selected.values()
                for f, x in [min(v, key=key)]
            ]
            for label, sample in [("normal", rows), ("one", sub)]:
                r = evaluate(sample, n, trim, "all", 5)
                out[f"{tag}_{n}_{label}"] = r
                print(
                    tag, n, label, r["runs"], len(r["species"]), r["scores"]["accuracy"]
                )
    d = json.loads((HERE / "results.json").read_text())
    assert (
        out["all_4_normal"] == d["pooled_full"]
        and out["all_6_normal"] == d["pooled_trim"]
    )
    (HERE / "sensitivity.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
