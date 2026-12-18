import profiles as pr


def main():
    job = pr.Run("0490 Count across species", [*pr.vs.SITES, "transfer"])
    p = pr.vs.rd.load()
    rows = {}
    for site in pr.vs.SITES:
        with job.stage(site) as st:
            rows[site] = pr.prepare(site, p, st)
    with job.stage("transfer"):
        result = {"metrics": pr.METRICS, "draws": pr.N}
        for target in pr.TRANSFER:
            tests = pr.evaluate(rows, target)
            v = tests["independent"]["scores"]
            z = v["full_plain"]
            tests["passes"] = (
                z[0] >= 0.65 and min(z[1:3]) >= 0.55 and z[0] > max(v["length"][0], v["level"][0])
            )
            print(target, v, tests["passes"])
            result[target] = tests
        pr.save(result)


if __name__ == "__main__":
    main()
