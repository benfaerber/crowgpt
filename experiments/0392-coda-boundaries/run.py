"""Check whether the shared timing survives removing coda durations."""

import json
from pathlib import Path

import boundaries as b

HERE = Path(__file__).resolve().parent


def run():
    bouts, _, _ = b.c.load()
    rows = b.observations(bouts)
    result = {
        "main": b.main([r for r in rows if r[0]]),
        "additional": b.main([r for r in rows if not r[0]]),
    }
    original = json.loads((HERE.parent / "0390-phase-errors" / "results.json").read_text())
    for name, table in result.items():
        audit = original[name]
        assert audit["n"] == table["start"]["n"]
        assert abs(audit["gain"]["mean"] - table["start"]["gain"]["mean"]) < 1e-10
    b.correct(result["main"])
    return result


if __name__ == "__main__":
    result = run()
    (HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    for label, table in result.items():
        print(label, table["negative_gaps"])
        for k, v in table.items():
            if isinstance(v, dict) and v["n"]:
                g = v["gain"]
                print(
                    k,
                    v["n"],
                    v["bouts"],
                    g["n"],
                    *[round(x, 4) for x in (v["paired"], v["crossed"], g["mean"], *g["ci"], g["p"])],
                    v.get("holm"),
                )
