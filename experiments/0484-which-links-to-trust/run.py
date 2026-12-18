import link_margin as lm

if __name__ == "__main__":
    r = lm.main()
    for k, v in r["summary"].items():
        print(k, v["ranks"], v["top_four"], round(v["mean_auc"], 3))
    print("Shared", r["shared"], "Other", r["other"])
