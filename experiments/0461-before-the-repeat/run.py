import json

import alarm_window as aw

if __name__ == "__main__":
    r = aw.run()
    (aw.HERE / "results.json").write_text(json.dumps(r, indent=1, allow_nan=False) + "\n")
    print(r["audit"])
    for k in ["500", "50"]:
        print(k, r[k]["all"]["flight"], r[k]["all"]["flights"])
