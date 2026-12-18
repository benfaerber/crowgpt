import visible

if __name__ == "__main__":
    result = visible.main()
    for k, x in result["predator"]["stats"].items():
        print(k, x["observed"], x["mean"], x["tail"])
    for k, x in result["natural"].items():
        print(k, x["female"], x["predator"])
