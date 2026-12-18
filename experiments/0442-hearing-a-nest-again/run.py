import argparse
import json

import match_nests as mn

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", choices=["A", "B"])
    args = parser.parse_args()
    for s in args.site or "AB":
        with mn.wa.Run(f"0442 Matching wild nests {s}", ["compare"]).stage("compare") as st:
            results = mn.run(s, st)
            (mn.HERE / f"site_{s.lower()}.json").write_text(
                json.dumps(results, indent=1, allow_nan=False) + "\n"
            )
