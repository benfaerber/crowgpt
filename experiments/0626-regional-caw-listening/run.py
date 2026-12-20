"""Build, register and read the 0626 blind listening pool."""

import argparse
import json

from fieldserver.core.paths import database_path
from fieldserver.stores.listening import ListeningStore

from regional_sitting import draw, references
from regional_sitting.draw import HERE, save
from regional_sitting.references import NAME
from regional_sitting.registration import register
from regional_sitting.score import read_results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["draw", "references", "register", "status", "score"])
    action = parser.parse_args().action
    if action == "draw":
        return draw.main()
    if action == "references":
        return references.main()
    db = database_path().resolve(strict=True)
    store = ListeningStore(db)
    pool = store.pool_by_name(NAME)
    if action == "register" and not pool:
        register(db, store)
        pool = store.pool_by_name(NAME)
    if not pool:
        raise SystemExit("No registered pool")
    print(f"{NAME} /listen/?pool={pool['id']}   {pool['answered']}/{pool['trials']}")
    if action == "score":
        result = read_results(store)
        if result.get("status") != "pending":
            save(HERE / "results.json", result)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
