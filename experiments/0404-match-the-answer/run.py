import json

import call_match as m


def run():
    with m.st.b.audit.c.Run("0404 Match finch replies across recordings", ["score"]).stage(
        "score"
    ) as stage:
        result = m.calculate(*m.st.read())
        stage.update(1, 1)
    return result


if __name__ == "__main__":
    results = run()
    (m.HERE / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
    print({k: sum(d.values()) for k, d in results["events"].items()}, results["weights"])
    for k, v in results.items():
        if isinstance(v, dict) and "source" in v:
            print(
                k,
                v["involved"],
                v["comparisons"],
                v["wins"],
                v["ties"],
                [
                    (
                        key,
                        z["n"],
                        z.get("positive"),
                        round(z.get("mean", 0) + 0.5, 4),
                        round(z.get("p", 1), 4),
                    )
                    for key in ("source", "recipient", "disjoint")
                    for z in (v[key],)
                ],
            )
