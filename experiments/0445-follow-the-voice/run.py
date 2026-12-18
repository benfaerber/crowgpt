import argparse
import json

import follow as fl

NAMES = ("juvenile", "adult", "jackdaw", "wild_A", "wild_B")


def main(tests):
    rd = fl.rd
    job = rd.Run("0445 Test voices", ["frozen", *tests])
    with job.stage("frozen"):
        p = rd.load()
        known = set(rd.ma.wa.nm.voice.read()["sha"])
    for name in tests:
        with job.stage(name):
            if name == "jackdaw":
                d = fl.subset(*fl.jackdaws())
            elif name in ("juvenile", "adult"):
                d = fl.ma.read()
                d = fl.subset(d, fl.ms.select(d, name))
            else:
                d = fl.ma.wa.read(name[-1])
            result = fl.compare(d, p, known, name)
            known.update(d["sha"])
            (rd.HERE / (name.lower() + ".json")).write_text(
                json.dumps(result, indent=1, allow_nan=False) + "\n"
            )
            print(name, result["primary"], result.get("reference"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tests", nargs="+", choices=NAMES)
    args = parser.parse_args()
    main(args.tests or NAMES)
