import sound_pairs

if __name__ == "__main__":
    r = sound_pairs.main()
    for k, t in r["models"].items():
        print(k, round(t["rank"], 4), t["at_least"], round(t["correlations"]["adjusted"], 4))
