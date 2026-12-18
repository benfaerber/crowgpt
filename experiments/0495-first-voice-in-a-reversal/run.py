import first_voice as fv

if __name__ == "__main__":
    out = fv.main()
    for name in ("confusing", "control"):
        print(name, out[name]["caller"]["summary"])
