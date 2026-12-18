import missed

if __name__ == "__main__":
    result = missed.main()
    print(result["checks"])
    print([(v["id"], v["delta"], v["as_large"]) for v in result["paired"]])
