import argparse
import json

import neighbor_count as nc


def save(key, result):
    (nc.HERE / (key + ".json")).write_text(json.dumps(result, allow_nan=False, indent=1) + "\n")


def main(sites):
    job = nc.Run("0458 Count from neighbors", ["inputs", *sites])
    with job.stage("inputs"):
        p = nc.vs.rd.load()
    out = {}
    for site in sites:
        with job.stage(site) as st:
            out[site] = nc.run(site, p, st)
            save(site.lower(), out[site])
            for key, v in out[site].items():
                print(site, key, len(v["groups"]), v["scores"].get("full_plain"))
    if set(out) == set(nc.vs.SITES):
        result = {"trials": nc.N, "order": nc.DECISIONS, "recovery": nc.RECOVERY}
        for group, members in (("jackdaws", ["contact"]), ("rooks", ["A", "B"])):
            result[group] = {k: nc.summary([out[t][k] for t in members]) for k in out[members[0]]}
            print(group, result[group]["nested"])
        save("results", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--sites", nargs="+", choices=nc.vs.SITES)
    main(p.parse_args().sites or nc.vs.SITES)
