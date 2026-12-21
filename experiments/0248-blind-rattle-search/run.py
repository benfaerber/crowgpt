"""Score blind reviews, waveform overlap and a label-free rhythm search."""

from overlap import check
from pulses import audit
from review import FROZEN, HERE, KEY, joined, output, save


def main():
    g = joined()
    counts, links = check()
    skip = {v[k] for k in ["a", "b"] for v in links}
    out = {"marks": FROZEN, "deck": KEY} | output(g)
    out.update(overlap=counts, modulation=audit(g))
    if skip:
        out["without_links"] = output([r for r in g if r["id"] not in skip])["check"][
            "all"
        ]
    save(HERE / "results.json", out)
    print(counts)
    print(out["check"]["all"])
    print(out["modulation"]["new"], out["modulation"]["all"])


if __name__ == "__main__":
    main()
