import group_overlap as go

if __name__ == "__main__":
    out = go.main()
    print(out["passes"], out["examples"])
    for row in out["groups"]:
        for key in ("primary", "unpaired", "same_file", "same_day", "half_or_more"):
            print(key, row[key])
