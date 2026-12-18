import json

import sum_groups as sg


def main():
    job = sg.Run("0493 Count by partition", [*sg.vs.SITES, "transfer"])
    p = sg.vs.rd.load()
    rows = {}
    for site in sg.vs.SITES:
        with job.stage(site) as st:
            rows[site] = sg.collect(site, p, st)
    with job.stage("transfer"):
        result = {"draws": sg.pr.N, "columns": sg.pr.METRICS + ["exact3", "exact5"]}
        for target in sg.pr.TRANSFER:
            result[target] = sg.compare(rows, target)
            print(
                target,
                result[target]["passes"],
                result[target]["independent"]["scores"]["full_plain_evidence8"],
            )
        (sg.HERE / "results.json").write_text(json.dumps(result, indent=1, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
