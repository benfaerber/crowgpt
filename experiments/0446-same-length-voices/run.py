import json

import fixed_voice as fv

if __name__ == "__main__":
    tests = ["forward", "reverse", "variant"]
    job = fv.Run("0446 Same length voices", ["inputs", *tests])
    results = {}
    with job.stage("inputs"):
        d = fv.rd.cs.cv.load()
        p = fv.rd.load()
        assert min(d["samples"]) >= 3600 and fv.rd.cs.cv.WIDTH == 3600
        assert not set(d["hash"]) & set(fv.rd.ma.wa.nm.voice.read()["sha"])
    for key in tests:
        with job.stage(key) as st:
            r = fv.test(d, p, key, st)
            results[key] = r
            print(
                key,
                {
                    k: [
                        v["reference_pairs"],
                        v["pair_coverage"],
                        round(v["results"]["start"]["score"], 3),
                        round(v["results"]["start"]["p"], 4),
                    ]
                    for k, v in r.items()
                },
            )
            print(r["5"]["results"])
    assert (
        abs(
            results["forward"]["None"]["results"]["full"]["score"]
            - json.loads((fv.rd.HERE / "jackdaw.json").read_text())["primary"]["score"]["voice"]
        )
        < 1e-10
    )
    z = results["forward"]["5"]["results"]["start"]
    results["passes"] = z["score"] >= 0.6 and z["p"] <= 0.05
    (fv.HERE / "results.json").write_text(json.dumps(results, indent=1, allow_nan=False) + "\n")
