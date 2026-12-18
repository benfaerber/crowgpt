import overlap_flags

if __name__ == "__main__":
    v = overlap_flags.main()
    for k, x in v.items():
        if isinstance(x, dict):
            r = x["all"]
            print(
                k,
                [r[h] for h in ["double", "true", "single", "false"]],
                x["true_mean"],
                x["false_mean"],
                x["auc_mean"],
                x["matched"],
                x["hits"],
            )
        else:
            print(k, x)
