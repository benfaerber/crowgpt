import json

import numpy as np
import rook_sets as rs


def run():
    a, b = rs.summary(2020), rs.summary(2022)
    pooled = {k: np.r_[a[k], b[k]] for k in a}
    assert pooled["quarter"].sum() == 16
    result = {k: rs.evaluate(v) for k, v in [("A", a), ("B", b), ("pooled", pooled)]}
    assert result["pooled"]["sizes"]["3"]["all"]["mixed"]["correct"] == 24
    assert result["pooled"]["sizes"]["quarter"]["all"]["mixed"]["correct"] == 16
    return result


if __name__ == "__main__":
    results = run()
    (rs.HERE / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
    for tag, d in results.items():
        print(tag, d["primary"])
        for k, z in d["sizes"].items():
            print(k, {t: (m["n"], m.get("mixed", {}).get("correct")) for t, m in z.items()})
