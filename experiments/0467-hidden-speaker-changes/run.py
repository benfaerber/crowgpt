import json

import hidden_switch as hs

if __name__ == "__main__":
    q = hs.main()
    for key, value in q["pooled"].items():
        print(key, value)
    (hs.HERE / "results.json").write_text(json.dumps(q, indent=1, allow_nan=False) + "\n")
