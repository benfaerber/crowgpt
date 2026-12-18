import posture as ps

if __name__ == "__main__":
    q = ps.main()
    print(q["key"], q["sign"], q["passes"], q["dates_good"])
    for g in q["groups"]:
        print(g["all"], g["within_second"], g["strict"])
        print(
            [round(v["accuracy"], 3) for v in g["frames"]], [round(v["accuracy"], 3) for v in g["bird"]]
        )
