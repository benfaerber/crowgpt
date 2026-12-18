import tag_clock as tc

if __name__ == "__main__":
    r = tc.main()
    print(r["inventory"]["states"], r["inventory"]["joins"])
