import travel

if __name__ == "__main__":
    out = travel.main()
    for k, v in out["scores"].items():
        print(k, round(v["all"]["accuracy"], 3), [round(g["all"]["accuracy"], 3) for g in v["groups"]])
    for a in out["audit"]:
        print(a["offset"], [round(v, 3) for v in a["max_mean"]])
