import before

if __name__ == "__main__":
    out = before.main()
    for k, s in enumerate(out["sessions"], 1):
        for name, row in s.items():
            print(
                k,
                name,
                row["count"],
                row["hits"],
                round(row["balanced"], 3),
                "{:.4g}".format(row["p"]),
                [round(v, 3) for v in row["median_ratio"]],
            )
    print(out["passes"])
