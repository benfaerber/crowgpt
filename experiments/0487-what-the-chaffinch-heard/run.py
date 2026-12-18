import rain_calls as rc

if __name__ == "__main__":
    r = rc.main()
    for k, x in r["pairs"].items():
        print(k, x["all"]["360"])
    print("Last", r["last_360"])
