import flags

if __name__ == "__main__":
    result = flags.main()
    print(result["union"]["delay"], result["union"]["file_unique"])
