"""Follow up the difference between reusing clips and one-to-one assignment."""

import json

import center_contrast as ct


def adjust(r):
    names = sorted(r, key=lambda k: r[k]["p"])
    lower = 0
    for i, k in enumerate(names):
        lower = min(1.0, max(lower, r[k]["p"] * (len(names) - i)))
        r[k]["holm"] = lower


def main():
    d = ct.data()
    tasks = {k: {"method": k} for k in ct.METHODS}
    tasks.update(
        {
            "extra": {"label": "extra"},
            "tighter": {"dt": 25000, "db": 1.5},
            "one_to_one": {"unique": True},
            "one_train": {"train_unique": True},
            "one_test": {"test_unique": True},
            "one_extra": {"unique": True, "label": "extra"},
            "one_background": {"unique": True, "method": "background"},
            "one_both": {"unique": True, "method": "both"},
            "one_tighter": {"unique": True, "dt": 25000, "db": 1.5},
        }
    )
    job = ct.cc.Run("0436 Matching sensitivity", list(tasks))
    out = {}
    for k, opts in tasks.items():
        with job.stage(k) as st:
            v = out[k] = ct.evaluate(d, permutations=True, stage=st, **opts)
            print(k, v["birds"], v["pairs"], round(v.get("rank", 0), 4), v.get("p"))
    adjust(out)
    (ct.cc.HERE / "checks.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
