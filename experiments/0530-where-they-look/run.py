import facing

if __name__ == "__main__":
    r = facing.main()
    print(r["passes"])
    for k in ("raw", "active", "main", "same_file", "past_zero", "close_distance", "little_motion"):
        print(k, {q: round(v, 3) if type(v) == float else v for q, v in r[k].items() if q != "daily"})
    for g in r["cohorts"]:
        print(g["raw"]["n"], g["matched"].get("n"), g["matched"].get("face"))
