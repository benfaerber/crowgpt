import json

import return_time as rt

if __name__ == "__main__":
    job = rt.st.ct.Run("0462 Flight latency by repeat", ["trials", "windows"])
    with job.stage("trials"):
        data = rt.read()
    with job.stage("windows") as st:
        z = rt.run(data, st)
        for k in ("reference", "order", "fixed"):
            print(k, z[k])
        print("held", z["cross"]["overall"])
        (rt.HERE / "results.json").write_text(json.dumps(z, indent=1, allow_nan=False) + "\n")
