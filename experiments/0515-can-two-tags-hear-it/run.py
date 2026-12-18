import concurrent_sound as cs

if __name__ == "__main__":
    cs.prepare()
    r = cs.main()
    for k in ("main", "smooth"):
        for j, p in enumerate(sorted(r["pairs"], key=lambda p: -p[k]["score"])):
            if j < 4 or p["pair"][0] <= 2 and 3 <= p["pair"][1] <= 4:
                z = p[k]
                w = p["marks"]
                print(
                    k,
                    j + 1,
                    p["pair"],
                    round(z["score"], 2),
                    z["lag"] / 50,
                    round(z["verify"], 2),
                    z["best_lag"] / 50,
                    *(round(a[1], 2) for a in z["top"][:2]),
                    w["count"],
                    w["lag"] / 50,
                    round(w["low"], 2),
                    round(w["high"], 2),
                )
    for row in r["controls"]:
        print(row["ratio"], row["main"])
