"""Check the first responding bird after the entire flock has been quiet."""

import json

import competitors as c
from crowgpt.progress import Run


def main():
    work = Run("0413 First other bird", ["flock", "colonies"])
    out = {}
    groups = {k: (g, days) for k, g, days in c.f.flocks()}
    g, days = groups["later"]
    for k, marks in days.items():
        groups[k] = (g, {k: marks})
    with work.stage("flock") as st:
        for i, k in enumerate(("early", "later", "7", "11", "18")):
            g, marks = groups[k]
            out[k] = {"main": c.analyze(g, marks), "repeat": c.analyze(g, marks, repeat=True)}
            st.update(i + 1, 5)
        gain = out["later"]["main"]["contrast"] - out["early"]["main"]["contrast"]
        rank = out["later"]["main"]["assign"]
        out["planned"] = {
            "gain": gain,
            "passes": gain >= 0.05
            and all(out[k]["main"]["contrast"] > 0 for k in ("7", "11", "18"))
            and rank is not None
            and rank["as_high"] == 1,
        }
    with work.stage("colonies") as st:
        for i, k in enumerate("AB"):
            g, marks = groups[k]
            out[k] = {
                "main": c.analyze(g, marks),
                "all_marks": c.analyze(g, marks, include=True),
                "repeat": c.analyze(g, marks, repeat=True),
            }
            st.update(i + 1, 2)
    (c.HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    print(out["planned"])
    for k, variants in out.items():
        if k == "planned":
            continue
        for mode, r in variants.items():
            print(
                k,
                mode,
                *[
                    (
                        r[t]["available"],
                        r[t]["positive"],
                        r[t]["both"],
                        round(r[t]["excess"] * 100, 2),
                        round(r[t]["pooled"] * 100, 2),
                    )
                    for t in ["partner", "other"]
                ],
                r.get("assign", {}).get("as_high") if r.get("assign") else "-",
                round(r.get("alternative", {}).get("excess", 0) * 100, 2),
            )


if __name__ == "__main__":
    main()
