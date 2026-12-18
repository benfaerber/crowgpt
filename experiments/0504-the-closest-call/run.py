import triples

if __name__ == "__main__":
    r = triples.main()
    print(r["main"]["delta"], r["main"]["shuffle"], r["passes"])
