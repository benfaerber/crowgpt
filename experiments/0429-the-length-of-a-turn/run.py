import json

import length_scores as sc

p = sc.p


def main():
    labels = ["read", "pairs", "siblings", "parents", "young", "unrelated"]
    job = p.Run("0429 Duration of the other turn", labels)
    with job.stage("read"):
        pairs, solo, _ = p.op.other()
        parents, sibs = p.op.family()
        young = [p.reverse_family(r) for r in parents]
        size = sum(u != v and h != d for u, d, _ in solo for v, h, _ in solo)
        fake = p.op.make_solo(solo)
    result = {}
    for label, rows in zip(labels[1:], (pairs, sibs, parents, young, fake)):
        with job.stage(label) as st:
            events = []
            n = size if label == "unrelated" else len(rows)
            for i, r in enumerate(rows):
                events.append(p.episodes(r))
                if i % 10 == 0 or i + 1 == n:
                    st.update(i + 1, n)
            result[label] = s = sc.score(events, placebo=label == "unrelated")
            print(label, s.get("permutation"))
            for k in ("main", "any", "tight", "close_lag", "unique", "later"):
                if k not in s:
                    continue
                t = s[k]
                print(
                    k,
                    t["units"],
                    t["pairs"],
                    t.get("five", {}).get("lower"),
                    [
                        round(t[y]["change"] * z, 2)
                        for y, z in [
                            ("five", 100),
                            ("ten", 100),
                            ("capped_ms", 1),
                            ("lag_ms", 1),
                            ("duration_ms", 1),
                            ("after_long_end", 100),
                        ]
                        if y in t
                    ],
                )
    a = result["pairs"]["main"]
    result["passes"] = (
        a["units"] >= 10
        and a["five"]["lower"] > 0.6 * a["units"]
        and a["five"]["change"] <= -0.04
        and abs(a["ten"]["change"]) < abs(a["five"]["change"])
    )
    (p.HERE / "results.json").write_text(json.dumps(result, indent=1, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
