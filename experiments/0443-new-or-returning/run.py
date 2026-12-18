import argparse
import json

import is_known as ik

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", choices=["A", "B"])
    site = parser.parse_args().site
    out = ik.run(site or "AB")
    if not site:
        print(out["combined"], out["passes"])
    for s in site or "AB":
        v = out[s]["voice"]
        print(s, v["test"], v["known"], v["novel"])
    if not site:
        (ik.HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
