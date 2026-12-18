"""Rebuild the context-code interpretation checks."""

import json

from correlate import compare
from marks import HERE, read

if __name__ == "__main__":
    results = compare(*read())
    assert results["pooled"]["base"]["strata"] == 58
    (HERE / "results.json").write_text(json.dumps(results, allow_nan=False, indent=2) + "\n")
