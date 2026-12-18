import quick_turn as qt

if __name__ == "__main__":
    out = qt.main()
    for k in qt.BINS:
        print(
            k,
            [
                [
                    (g.get(h, {}).get("n"), round(g.get(h, {}).get("accuracy", 0), 3))
                    for h in ["all", "near"]
                ]
                for g in out[k]
            ],
        )
    print(out["passes"])
