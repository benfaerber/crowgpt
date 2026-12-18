import cut_check as cc

if __name__ == "__main__":
    r = cc.main()
    print(r["matches"])
    for k in ("all", "other"):
        a = r[k]
        print(k, a["ratios"], a["direct_r"], a["permuted"], a["omit_site"], a["omit_type"])
        for name, t in a["distortion"].items():
            print(
                name,
                round(t["ratio"], 3),
                t["fraction"],
                t["matched"],
                round(t["r"][1], 3),
                round(t["abs_peak"][1], 3),
            )
