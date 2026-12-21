from collections import Counter

from reading import HERE, controls, natural, read, save


def main():
    data = read()
    out = {
        kind: dict(Counter(r["quality"] for r in data if r["kind"] == kind))
        for kind in ["real", "solo", "mix"]
    }
    print(out)
    for key, accepted in [("clear", "C"), ("all", "CW")]:
        out[key] = controls(data, accepted)
        print(key, out[key])
    out["natural"] = natural(data)
    for k in ("clear10", "all10"):
        print(k, out["natural"][k])
    for q in out["natural"]["cases"]:
        print(q["name"], q["quality"], q["k"], q["pace"], q["elapsed"], q["next_a"])
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
