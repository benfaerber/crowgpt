import falling

if __name__ == "__main__":
    out = falling.main()
    for key in ("all", "unmarked", "references"):
        print(key, [(r["all"]["n"], r["all"]["tone"], r["all"]["voice"]) for r in out[key]])
