"""Run name_audit.py before running the other controls."""

import json

import matched_id as m


def main():
    a = m.a
    l = m.l
    audit = json.loads((a.HERE / "audit.json").read_text())
    work = l.audit.c.Run("0416 Listener controls", ["size_and_rate", "same_sequence"])
    with work.stage("size_and_rate") as stage:
        reference, q = l.enroll(l.read())
        passive = [r for r in q if r.mode in l.PASSIVE]
        rates = {k: m.close_rivals(reference, passive, k) for k in ["calls", "fraction", "number"]}
        thinned = {k: m.thin(reference, passive, k) for k in [25, 100]}
        stage.update(1, 1)
    with work.stage("same_sequence") as stage:
        same = m.shared(reference)
        stage.update(1, 1)
    criteria = (
        audit["later"]["wins"] > audit["mismatch"]["wins"]
        and min(
            audit["side"]["Left"]["wins"], thinned[100]["wins"], min(t["wins"] for t in rates.values())
        )
        >= 0.60
        and same["live"]["by_rule"]["full"]["credit"] > same["live"]["pairs"] / 2
    )
    out = {"rivals": rates, "size": thinned, "same": same, "passes": criteria}
    (a.HERE / "results.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    print(criteria, {k: v["wins"] for k, v in rates.items()})
    print({k: (v["wins"], v["at_cap"]) for k, v in thinned.items()})
    print({k: v["by_rule"] for k, v in same.items()})


if __name__ == "__main__":
    main()
