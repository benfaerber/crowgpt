import components

if __name__ == "__main__":
    out = components.main()
    for k, item in out.items():
        print(k, item["kept_per_part"], item["sizes"])
        for label, v in item.items():
            if type(v) is dict and "extra_drop" in v:
                print(label, v["match_drop"], v["extra_drop"], v["missed_drop"])
