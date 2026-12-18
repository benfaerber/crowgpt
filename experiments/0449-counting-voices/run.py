import argparse
import json

import voice_sets as vs


def save(key, result):
    (vs.HERE / (key + ".json")).write_text(json.dumps(result, allow_nan=False, indent=1) + "\n")


def main(sites):
    job = vs.Run("0449 Voice diversity", ["inputs", *sites])
    with job.stage("inputs"):
        p = vs.rd.load()
    out = {}
    for site in sites:
        with job.stage(site) as st:
            out[site] = vs.run(site, p, st)
            save(site.lower(), out[site])
            for key, v in out[site].items():
                print(site, key, v["focals"], len(v["groups"]), v["scores"].get("first"))
    if set(out) == set(vs.SITES):
        result = {"trials": vs.DRAWS, "order": vs.TESTS}
        for group, members in (("jackdaws", ["contact"]), ("rooks", ["A", "B"])):
            result[group] = {k: vs.species([out[t][k] for t in members]) for k in out[members[0]]}
            print(group, result[group]["nested"])
        save("results", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--sites", nargs="+", choices=vs.SITES)
    main(p.parse_args().sites or vs.SITES)
