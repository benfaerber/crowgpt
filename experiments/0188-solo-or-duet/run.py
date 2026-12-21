from duet import HERE, experiment, save

if __name__ == "__main__":
    save(HERE / "results.json", experiment())
