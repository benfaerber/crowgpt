import json

import center_contrast as ct


def main():
    job = ct.cc.Run("0436 Matched fit", ["refit", "controls"])
    with job.stage("refit") as st:
        d = ct.data()
        m = ct.evaluate(d, permutations=True, stage=st)
        print(m)
    with job.stage("controls"):
        results = {k: ct.evaluate(d, k) if k != "center" else m for k in ct.METHODS}
        results["extra"] = ct.evaluate(d, label="extra")
        results["tighter"] = ct.evaluate(d, dt=25000, db=1.5)
        results["one_to_one"] = ct.evaluate(d, unique=True)
        for k, v in results.items():
            print(k, v["birds"], round(v.get("rank", 0), 4), round(v.get("all", 0), 4))
        results["passes"] = bool(
            m.get("rank", 0) >= 0.65
            and m.get("p", 1) <= 0.05
            and len(m["colonies"]) == 2
            and all((r["rank"] or 0) > 0.5 for r in m["colonies"].values())
        )
        (ct.cc.HERE / "results.json").write_text(json.dumps(results, indent=1, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
