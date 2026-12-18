import argparse
import json

import two_at_nest as tn


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--diagnostics", action="store_true", help="Check the target audio alone")
    args = parser.parse_args()
    tasks = ["load", "episode"] + ([] if args.diagnostics else ["identity"])
    job = tn.Run("0434 Rook exchange check", tasks)
    with job.stage("load") as st:
        if not tn.CACHE.exists():
            tn.prepare(st)
        d = tn.read()
    with job.stage("episode"):
        diag = tn.diagnostics(d)
        (tn.HERE / "diagnostics.json").write_text(json.dumps(diag, indent=1, allow_nan=False) + "\n")
        print(diag["network"], diag["alternation"], diag["clusters"]["voice"], diag["delays"])
    if args.diagnostics:
        return
    with job.stage("identity"):
        result = tn.score(d, tn.sa.read())
        (tn.HERE / "results.json").write_text(json.dumps(result, indent=1, allow_nan=False) + "\n")
        for k in ("nest", "winter"):
            for f, z in result[k].items():
                print(k, f, *(round(z[v][t], 3) for v in ("focus", "all") for t in ("joint", "single")))


if __name__ == "__main__":
    main()
