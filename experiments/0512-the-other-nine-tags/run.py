import transfer_burst as b

if __name__ == "__main__":
    b.prepare()
    r = b.main()
    for k, v in r["hours"].items():
        m = v["main"]
        print(
            k,
            v["n"],
            v["groups"],
            round(m["mean"], 3),
            m["tail"],
            round(m["event_rank"], 3),
            round(v["balanced"], 3),
            [
                (v[u]["n"], round(v[u]["score"] or 0, 3))
                for u in ("first", "gap", "sparse", "quiet", "loud")
            ],
        )
    print(r["passes"], r["primary"])
    for k, v in r["contrasts"].items():
        print(k, round(v["a"], 3), round(v["b"], 3), v["tail"], v["wins"])
    print(r["match"], r["close"])
