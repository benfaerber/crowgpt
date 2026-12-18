import json

import absent_rank as ar

if __name__ == "__main__":
    results = ar.analyse()
    (ar.HERE / "results.json").write_text(json.dumps(results, indent=1, allow_nan=False) + "\n")
    print(results["audit"])
    for key in ar.TABLES:
        r = results[key]
        print(key, r["scores"]["primary"])
        if key == "calls":
            for row in r["sessions"]:
                print(row)
            print(r["unpaired"])
            for k, v in r["scores"].items():
                print(k, v["differences"], v["by_month"]["correct"])
