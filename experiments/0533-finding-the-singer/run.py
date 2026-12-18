import reserved

if __name__ == "__main__":
    r = reserved.main()
    for k, v in r["scores"].items():
        print(k, v["all"], [round(g["all"]["accuracy"], 3) for g in v["groups"]])
    print(r["verification"], r["sensors"], r["passes"])
