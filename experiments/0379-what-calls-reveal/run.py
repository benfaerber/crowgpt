from field_notes import OUT, page

if __name__ == "__main__":
    dest = OUT / "index.html"
    text = page()
    dest.write_text(text)
    print(dest, len(text.encode()), "bytes")
