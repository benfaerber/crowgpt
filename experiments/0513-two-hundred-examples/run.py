import repertory as rp

if __name__ == "__main__":
    out = rp.main()
    y = out["timing"]
    print(out["crosswalk"])
    print(y["main"], y["site"], y["rms_in_pcm_steps"], y["peak_range"], y["window_check"])
    for k in ("groups", "lag", "band"):
        for name, val in y[k].items():
            print(name, val["n"], val["units"], val["higher"], round(val["ratio"], 3), val["tail"])
