import untrained_voices as uv

if __name__ == "__main__":
    result = uv.main()
    for k, v in result["tests"].items():
        print(k, v["links"], v["pairs"], v["missing"], v["tied"])
