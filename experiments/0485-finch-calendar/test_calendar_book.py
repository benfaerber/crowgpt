import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calendar_book as cb  # isort: skip

import json

import numpy as np
import pytest


def test_omit_diagonal():
    r = cb.as_matrix(np.array([[73, 0.1], [0.2, 105]]))
    assert r == [[None, 0.1], [0.2, None]]


def test_script_literal_cannot_end_script():
    payload = {"rows": [], "checks": {}}
    title = "</script><b>do not execute</b>"
    page = cb.build(payload, [[title, "https://localhost/"]])
    assert title not in page
    assert page.count("</script>") == 3
    assert page.count("<script") == 3
    blob = page.split('<script type="application/json" id="study">')[1].split("</script>")[0]
    assert json.loads(blob)["credits"][0][0] == title


def test_reject_non_https_sources(tmp_path):
    f = tmp_path / "credits.json"
    assert cb.source_note(f) == []
    for source in ["file:///tmp", "https:", "javascript:alert(1)"]:
        f.write_text(json.dumps([["bad", source]]))
        with pytest.raises(ValueError):
            cb.source_note(f)
