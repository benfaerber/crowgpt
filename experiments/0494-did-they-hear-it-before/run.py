import json

import rule_log as rl


def main():
    records, totals, check = rl.read()
    observations = []
    for r in records:
        row = rl.audit(r)
        observations.append(row)
        print(row["id"], row["return"])
    trials = [q for r in records for q in r.all]
    totals.update(
        missing_caller=sum(not q.caller for q in trials),
        no_reward_flag=sum(q.target and not q.interrupt and not q.food for q in trials),
        late_interrupts=sum(q.rt > 6000000 for q in trials),
    )
    summary = {"logs": totals, "rebuild": check, "records": observations}
    (rl.HERE / "results.json").write_text(json.dumps(summary, indent=1, allow_nan=False) + "\n")
    print(totals, check)


if __name__ == "__main__":
    main()
