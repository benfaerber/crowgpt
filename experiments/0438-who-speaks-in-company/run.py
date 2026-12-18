import json

import scold_rank as sr

if __name__ == "__main__":
    r = sr.main()
    (sr.HERE / "results.json").write_text(json.dumps(r, indent=1, allow_nan=False) + "\n")
    print(r["scores"]["rank"])
    print({k: (v["score"], v["p"]) for k, v in r["scores"].items()})
    print(r["tally"], r["latency"])
