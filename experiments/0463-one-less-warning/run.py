import json

import paired_hazard as ph

if __name__ == "__main__":
    result = ph.main()
    print(result["paired"]["all"]["flee"]["joint"])
    print(result["timing"])
    (ph.HERE / "results.json").write_text(json.dumps(result, allow_nan=False, indent=1) + "\n")
