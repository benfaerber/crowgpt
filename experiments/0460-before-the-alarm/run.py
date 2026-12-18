import json

import seet_score as ss

if __name__ == "__main__":
    r = ss.run()
    (ss.st.HERE / "results.json").write_text(json.dumps(r, indent=1, allow_nan=False) + "\n")
    for k in "23":
        print(k, r[k]["pairs"]["all"]["scan"], r[k]["leave_area"]["scan"])
    print(r["forecast"])
