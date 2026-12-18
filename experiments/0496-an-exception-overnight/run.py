import rule_return as ex

if __name__ == "__main__":
    out = ex.main()
    print(out["passes"], out["primary"]["first"])
    for r in out["records"]:
        print(r["id"], r["primary"], r["tests"]["first"])
