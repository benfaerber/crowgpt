import acoustic_key as ak

if __name__ == "__main__":
    result = ak.check()
    print(result["all"], result["passes"])
    for k, v in result["scores"].items():
        print(k, v["average"])
