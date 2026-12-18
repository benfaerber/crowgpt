"""Assemble the entire labeled diagnostic for local use, with no network calls."""

import json

from ledger import OUT, assemble, build  # isort: skip
from rook_examples import examples


def main():
    study, (files, groups) = build()
    study["examples"] = examples(files, groups)
    credits = OUT / "credits.json"
    study["credits"] = json.loads(credits.read_text()) if credits.exists() else []
    page = assemble(study)
    dest = OUT / "index.html"
    dest.write_text(page)
    print(dest, dest.stat().st_size, "bytes")
    for graph in study["groups"]:
        print(graph["birds"])
        print({k: v["first"] for k, v in graph["check"].items()})
    print("Evaluations:", *study["listener"])


if __name__ == "__main__":
    main()
