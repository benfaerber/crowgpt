import json

import relative_id as ri


def main():
    job = ri.Run("0431 Relative identity", ["score"])
    with job.stage("score"):
        result = ri.solve(ri.cv.load())
        (ri.HERE / "results.json").write_text(json.dumps(result, indent=1, allow_nan=False) + "\n")
        for key, r in result.items():
            print(key, [(k, round(v["paired"]["score"], 3)) for k, v in r.items()])
            print(r["voice"]["paired"], r["voice"]["solo"], r["voice"]["bundle"])


if __name__ == "__main__":
    main()
