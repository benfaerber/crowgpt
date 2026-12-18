import json

import group_number as g


def run():
    train, test = (g.dataset(k) for k in ("original", "additional"))
    return g.evaluate(train, test)


if __name__ == "__main__":
    out = run()
    (g.HERE / "results.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    for k, z in out["all"].items():
        print(k, z["exact"], z["by_day"], z["size_correct"], z["balanced"], z["large_exact"])
    print(out["contrasts"], out["passes"])
