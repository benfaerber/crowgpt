import motion_scores as ms

if __name__ == "__main__":
    r = ms.main()
    print(r["passes"], r["speakers_above"])
    for g in r["cohorts"]:
        for k in ("all", "rotate", "matched"):
            print(k, {q: round(v, 4) for q, v in g[k].items()})
