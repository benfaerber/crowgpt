import argparse
import json

import slice_score as ss

fx = ss.fx
SITES = ("A", "B", fx.CROW)


def main(sites):
    job = fx.Run("0450 Voice transfer", ["inputs", *sites])
    with job.stage("inputs"):
        p = fx.rd.load()
        known = set(fx.wa.nm.voice.read()["sha"])
    for site in sites:
        with job.stage(site) as st:
            d = fx.read(site)
            assert not set(d["sha"]) & known and not set(d["whole_sha"]) & known
            known.update(d["whole_sha"])
            out = ss.run(d, p, site, st)
            (fx.HERE / f"results_{site.lower()}.json").write_text(
                json.dumps(out, indent=1, allow_nan=False) + "\n"
            )
            for k, v in out.items() if site == fx.CROW else [(site, out)]:
                print(
                    k,
                    [
                        (
                            m,
                            v[m]["birds"],
                            v[m]["triples"],
                            round(v[m].get("supported", {}).get("first", 0), 3),
                        )
                        for m in ("5", "1", "20", "None", "pre")
                    ],
                )
                print(v["5"].get("supported"), v.get("passes"))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--sites", nargs="+", choices=SITES)
    main(p.parse_args().sites or SITES)
