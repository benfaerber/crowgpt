import map_check as mc

if __name__ == "__main__":
    r = mc.main()
    for k, v in r["boot"]["aligned"].items():
        if k in mc.SCHEMES:
            print(k, v["ratio_of_means"], v["larger"])
