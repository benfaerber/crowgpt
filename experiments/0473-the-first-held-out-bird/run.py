import label_order as lo

if __name__ == "__main__":
    r = lo.main()
    print(r["cells"], r["unmapped_errors"], r["corrected_errors"], r["realigned"]["recall"])
