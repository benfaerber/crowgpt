import room_match as rm

if __name__ == "__main__":
    out = rm.main()
    print(out["passes"])
    for k, v in enumerate(out["sessions"], 1):
        for typ, part in v.items():
            for group, value in part.items():
                p = value["primary"]
                print(
                    k,
                    typ,
                    group,
                    p["n"],
                    p["good"],
                    p["wrong"],
                    round(p["coverage"], 3),
                    round(p["accuracy"] or 0, 3),
                    round(p["all"], 3),
                    round(value["raw"], 3),
                    value["shift"]["good"],
                    value["shift"]["wrong"],
                )
