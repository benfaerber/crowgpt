import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import call_tables as c  # isort: skip
import numpy as np


def test_data_sort_same_start_missing_and_neighbors():
    data = """caller_id,partner_id,day_number,start_time_sec_since_light,end_time_sec_since_light,next_call_latency,previous_call_latency,previous_call_missing_data,next_call_missing_data,previous_call_duration,duration,next_call_duration,calls
A,B,2,0.1,0.2,,,True,True,8,.1,8,W
B,A,1,2,2.13,,0.5,1,1,8,.13,,S
B,A,1,1.0,1.14,0.5,,1,0,8,.14,8,T
A,B,1,1.0,1.11,0.5,,1,0,8,.11,8,T
A,B,1,1.5,1.65,0.5,0.5,0,0,8,.15,8,D
A,B,1,1.5,1.66,0.5,0.5,0,1,8,.16,8,X
"""
    v = c.split(c.columns(io.StringIO(data)))
    assert v["rows"] == 6 and v["gaps"] == 1 and v["mismatch"] == 0
    np.testing.assert_equal(v["t"], [1000000, 1000000, 1500000, 2000000, 100000])
    np.testing.assert_equal(v["segment"], [0, 0, 0, 1, 2])
    np.testing.assert_equal(v["side"], [0, 1, 0, 1, 0])
    np.testing.assert_equal(v["features"][:, 0], [0.11, 0.14, 0.15, 0.13, 0.1])
    assert np.isnan(v["features"][:, 1:]).all()
    assert v["label"].tolist() == list("TTDSW")
