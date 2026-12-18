import collisions

if __name__ == "__main__":
    out = collisions.main()
    for k, v in out.items():
        if k == "by_table":
            for table, row in v.items():
                print(table, row["all"])
        else:
            print(k, v)
