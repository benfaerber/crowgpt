import backpack as bp

if __name__ == "__main__":
    a = bp.main()
    print(a["passes"])
    for k, v in {
        "primary": a["primary"],
        "all": a["all"],
        "break": a["break"],
        "raw": a["raw"],
        **a["bands"],
        **a["shift"],
    }.items():
        z = v["pairs"]
        print(
            k,
            v["events"],
            round(z["score"], 3),
            z["above"],
            z["tail"],
            z["total"],
            [round(x, 2) for x in z["scores"]],
            v.get("ratios", {}),
        )
