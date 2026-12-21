"""Audit, before testing changes of timing."""

from subjects import HASH, HERE, by, call_table, report, save


def main():
    g = call_table()
    z = {k: report(v) for k, v in ({"all": g} | by(g, "population")).items()}
    print(z["all"])
    for key in ["austria", "spain"]:
        print(key, z[key]["shared_strict"])
    save(HERE / "results.json", {"sha256": HASH} | z)


if __name__ == "__main__":
    main()
