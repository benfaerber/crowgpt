import keep_call

if __name__ == "__main__":
    out = keep_call.main()
    for k, v in out.items():
        if type(v) is dict:
            print(k, v["total"])
    print(out["passes"], out["plan"]["groups"])
