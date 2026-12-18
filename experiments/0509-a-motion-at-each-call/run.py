import motion

if __name__ == "__main__":
    z = motion.main()
    print(z["passes"])
    for k, t in z.items():
        if isinstance(t, dict) and "score" in t:
            print(k, round(t["score"], 4), round(t["rank"], 3), t["above"], t["null"]["tail"])
