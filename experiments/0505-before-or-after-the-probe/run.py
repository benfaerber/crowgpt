import flank

if __name__ == "__main__":
    for k, r in flank.main().items():
        print(k, r["main"]["estimate"], r["shuffle"], r["passes"])
