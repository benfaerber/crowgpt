import json

import sessions as ss


def main():
    job = ss.Run("0492 Calls across sessions", [*ss.vs.SITES, "report"])
    p = ss.vs.rd.load()
    rows = {}
    for site in ss.vs.SITES:
        with job.stage(site) as st:
            d = ss.vs.load(site)
            cases = list(ss.designs(d))
            results = []
            for i, case in enumerate(cases):
                results.append(ss.evaluate(site, d, p, case))
                st.update(i + 1, len(cases))
            rows[site] = {
                "pairs": results,
                "scores": {
                    str(k): ss.pr.means([r["scores"] for r in results if r["k"] == k]) for k in ss.K
                },
            }
    with job.stage("report"):
        out = {"draws": ss.N, "columns": ss.METRICS, "sites": rows}
        for name, sites in ss.pr.TRANSFER.items():
            summary = {}
            for k in ["3", "5"]:
                m = ss.pr.means([rows[t]["scores"][k] for t in sites])
                primary = m["full_plain_hidden"][0]
                passed = primary >= (0.05 if k == "3" else 0.01) and primary > max(
                    m[t + "_hidden"][0] for t in ("length", "level")
                )
                summary[k] = {"scores": m, "passes": passed}
                print(name, k, passed, m["full_plain_hidden"], m["full_plain_given"])
            out[name] = summary
        (ss.HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
