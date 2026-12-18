import argparse
import json

import stretches as st


def main(sites):
    job = st.Run("0459 Natural groups", ["inputs", *sites])
    with job.stage("inputs"):
        p = st.vs.rd.load()
    for site in sites:
        with job.stage(site):
            out, rows = st.run(site, p)
            for key, d in (("results", out), ("blocks", rows)):
                (st.HERE / f"{key}_{site.lower()}.json").write_text(
                    json.dumps(d, indent=1, allow_nan=False) + "\n"
                )
            for key in st.GROUPS:
                u = out[key]["count"]
                print(site, key, u["comparisons"], u["files"], u.get("scores"))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--sites", nargs="+", choices=list("AB"))
    main(p.parse_args().sites or list("AB"))
