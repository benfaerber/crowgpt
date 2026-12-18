import agree

if __name__ == "__main__":
    r = agree.main()
    print(r["passes"])
    for key in ("main", "shift", "wide", "delay"):
        v = r[key]
        print(
            key,
            v["weak"]["hits"],
            v["other"]["hits"],
            v["pair_mean"],
            [(a["hits"], a["n"]) for a in v["pairs"]],
        )
    print(r["main"]["weak"])
    for k, y in r["main"]["status"].items():
        print(k, y["hits"], y["n"], y["median"], y["delay_ms"])
