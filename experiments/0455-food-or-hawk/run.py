import json

import feeding as fd

if __name__ == "__main__":
    r = fd.main()
    r["D_followup"] = fd.count_audit()
    (fd.HERE / "results.json").write_text(json.dumps(r, indent=1, allow_nan=False) + "\n")
    print(r["audit"])
    print(r["acoustic"]["duty"])
    print(r["counts"]["per_bird"])
