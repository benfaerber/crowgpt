"""Score each matched call contrast using training birds from other dates."""

from projection import HERE, analyze, sources  # isort: skip

import json

from crowgpt.progress import Run

if __name__ == "__main__":
    train, codes = sources()
    run = Run("0366 Held-bird context prediction", ["randomization"])
    with run.stage("randomization") as stage:
        result = analyze(train, codes, train, codes, stage.update)
    (HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
