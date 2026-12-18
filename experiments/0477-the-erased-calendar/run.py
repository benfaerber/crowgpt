import erased

if __name__ == "__main__":
    out = erased.main()
    for k, r in out.items():
        print(k, r["hits"], r["order_accuracy"], r["whole"])
