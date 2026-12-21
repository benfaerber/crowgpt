# Reproducing the joint request test

Use the CrowGPT environment. Start in Bash at the repository root.

```bash
export PYTHONPATH="$PWD/crowgpt/src"
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
export NUMEXPR_NUM_THREADS=8 BLIS_NUM_THREADS=8
export TF_NUM_INTRAOP_THREADS=8 TF_NUM_INTEROP_THREADS=1
python_bin="$PWD/crowgpt/.venv/bin/python"
cpu=(nice -n 19 env CUDA_VISIBLE_DEVICES='' "$python_bin" -u)
gpu=(nice -n 19 "$python_bin" -u)
cd experiments/0630-call-type-and-region
"${cpu[@]}" -m pytest -q test_0630.py
"${cpu[@]}" run.py --replay
```

The replay needs the checked-in decisions and aggregate reports. It
recomputes the paired estimates, intervals and verdict and checks
`results.json` for equality. It does not reclassify or reconstruct
audio. In the decision table, `row, cell = divmod(id, 42)` and
`type_index, place_index = divmod(cell, 7)`. All are zero based.
[draws.json](draws.json) gives the two orders and seeds. The same
position in a batch of 64 receives the same seed across all 42 cells.
A single-clip CLI seed will give a new example.

| Column | Meaning |
|---|---|
| samples | Number of audio samples at 24 kHz |
| isolated | Number of isolated calls found by 0326's detector |
| crow | Median American Crow score on the isolated calls used |
| west | West probability from those calls, 0.50 or higher votes West |
| six | Index of the winning region |
| gap_crow | American Crow score for a quiet piece |
| west_gap, gap_model | West probability on that piece from the call and quiet judges |
| bout_crow | Strongest American Crow detector score on the filtered whole bout |
| human_vote, caw_probability | Forced four-way type index and probability for class zero from the human-trained judge |
| teacher_vote | CawDex type index, including unknown for an abstention |
| teacher_caw through teacher_flight | Five independent CawDex scores |

A missing measurement is NaN. All requested rows stay in the table.
Intervals are always [estimate, lower 95% limit, upper 95% limit].
In the type tables the rows follow request order, including flight call
and unknown. Columns are the four human classes, or the five teacher
classes and unknown. The human model has no flight class.

## Full run with local inputs

Use a fresh output directory in a separate checkout when repeating
training. The scripts protect the original checkpoint and its token
copy. They require the exact six-second bout store, its earlier
`call_types.json`, `tokens-6s`, `tokens-6s-ct`, human annotations,
catalogue, CawDex head, BirdNET weights and the finetuned decoder.
Keep [0625's](../0625-region-token/REPRODUCING.md) frozen people split,
microphone assignment, region lookup, judges and overlap reference in
`data/experiments/0625-region-token`. The two experiments compare
codec bytes, verify the split and reuse the real-call checks. Reserve
the GPU in the calendar before training or sampling.

```bash
"${cpu[@]}" check_data.py
"${cpu[@]}" cawdex.py
"${cpu[@]}" check_teacher.py
"${cpu[@]}" field_labels.py
"${cpu[@]}" make_tokens.py
"${cpu[@]}" judge_real.py
"${gpu[@]}" train_joint.py
"${gpu[@]}" draw_joint.py
"${cpu[@]}" hear_joint.py
"${cpu[@]}" overlap.py
"${cpu[@]}" run.py
"${cpu[@]}" run.py --replay
"${cpu[@]}" examples.py
```

Use separate processes for torch and BirdNET. The CawDex pass pools
embeddings from already segmented crow bouts without a second species
selection. It pads a short first window, keeps later windows only at
1.5 seconds or longer, and applies the two 300 Hz high-pass filters.
`cawdex.py` creates the pilot features. `check_teacher.py` checks
the pilot against ffmpeg, BirdNET's RecordingBuffer and the field
classifier for every California bout, using the same short-window rule.
`field_labels.py` runs that field path for every American Crow and
verifies the California counts against the cross-check. Those are the
labels used by the definitive model. Only the pilot used SciPy and soxr
for this step. The [plan correction](PLAN.md#pre-sampling-correction-2026-12-20-2009-denver)
predates sampling. To reproduce the unsampled pilot, use the scripts
at commit `7d796714` separately with the same inputs.

The generator restores no old weights. Only the prefix metadata,
type token and dependent offsets in the copy change. The trainer
adds channel and region at batch time. `draw_joint.py` can resume a
partial run with the same ledger. `hear_joint.py --partial` can cache
features for completed batches. Its normal run verifies completeness
and each source hash. The final scorer requires all rows and the
memorisation result.

Two descriptive checks in the report leave the planned verdict alone.
`supplementary_joint_votes` counts California and caw votes on the
same request, counting missing isolation as failure. The
`supplementary_first_long` rows group successive draws into fours and
keep the first clip of at least one second in each group. This mimics
the worker's retry rule. There is no selection by judge score. The
labelled examples use the first common row of six clips meeting the
same duration minimum. They collect no grades.

For a real operator request, run this separately from the repository
root with the thread limits above. It uses Flask's test client, a
temporary database and the real worker and CLI on CPU. It verifies
the served WAV against a CLI draw with the same final seed and saves a
diagnostic clip under the model's `samples/` folder. Repeating this smoke test gives a
fresh seed and rewrites `request.json`.

```bash
nice -n 19 env CUDA_VISIBLE_DEVICES='' PYTHONPATH=crowgpt/src:fieldserver/src \
  fieldserver/.venv/bin/python -u experiments/0630-call-type-and-region/check_request.py
```
