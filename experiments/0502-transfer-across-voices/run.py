import new_voices as nv

if __name__ == "__main__":
    v = nv.main()
    print(v["passes"], v["single"]["voice"]["full"], v["matched"]["voice"]["opening"])
