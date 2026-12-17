"""Order the checklists worth fetching: outings with usable sound, one per
observer, then a second each, and so on.

    crowgpt/.venv/bin/python experiments/0329-who-else-was-there/worklist.py
"""

import hashlib
import json
from collections import defaultdict

from outings import CACHE, OutingSounds


def shuffled(checklists: list[str]) -> list[str]:
    return sorted(checklists, key=lambda checklist: hashlib.sha256(checklist.encode()).hexdigest())


def main() -> None:
    by_observer = defaultdict(list)
    for outing in OutingSounds().load():
        by_observer[outing.observer].append(outing.checklist)
    turns = [(turn, checklist) for found in by_observer.values() for turn, checklist in enumerate(shuffled(found))]
    ordered = [checklist for _, checklist in sorted(turns)]
    (CACHE / "worklist.json").write_text(json.dumps(ordered))
    print(f"{len(ordered)} outings from {len(by_observer)} observers")


if __name__ == "__main__":
    main()
