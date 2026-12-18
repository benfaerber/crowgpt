import json

import third_voice as tv

if __name__ == "__main__":
    out = tv.main()
    for site in out:
        print(site["channel"], site["n"], site["verified"], site["labels"])
        for k, r in site["results"].items():
            print(k, r["ranks"], r["pair_correct"], r["pair_right_partner"])
    (tv.HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
