# Reproducing 0625

## Check the numbers without audio or weights

Use the CrowGPT environment. Start at the repository root in Bash.

```bash
export PYTHONPATH="$PWD/crowgpt/src"
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
export NUMEXPR_NUM_THREADS=8 BLIS_NUM_THREADS=8
export TF_NUM_INTRAOP_THREADS=8 TF_NUM_INTEROP_THREADS=1
python_bin="$PWD/crowgpt/.venv/bin/python"
cpu=(nice -n 19 env CUDA_VISIBLE_DEVICES='' "$python_bin" -u)
gpu=(nice -n 19 "$python_bin" -u)
cd experiments/0625-region-token
"${cpu[@]}" -m pytest -q test_0625.py
"${cpu[@]}" run.py --replay
"${cpu[@]}" five.py replay
"${cpu[@]}" run.py --replication --replay
```

The replays recompute the estimates and intervals and check the saved
JSON for equality. They use the stored judge gates, copy checks and three
compressed tables of decisions on generated audio. They do not refit
or listen to anything.

For a row in `decisions.csv.gz` or `decisions-five.csv.gz`, take
`draw, request = divmod(id, 7)`, then `pin, row = divmod(draw, 512)`.
The zero-based order, batch size and seeds are in [draws.json](draws.json).
Within a batch, all requests used the same seed with the same 64 row
positions, even after some rows ended. A seed on the single-bout CLI
therefore makes a fresh example.

The original sample had too few scorable calls in seven cells. The
[replication](replication/PLAN.md) uses a fresh set of seeds and 2,048
rows per microphone. For its `replication/decisions.csv.gz`, use
`pin, row = divmod(draw, 2048)` and [its own ledger](replication/draws.json).
These tables have overlapping row numbers and must stay separate.

| Column | Meaning |
|---|---|
| `samples` | Number of samples at 24 kHz |
| `isolated` | Count of isolated calls found in the bout |
| `crow` | Median American Crow score for the calls used |
| `west` | West probability from the call judge, at least 0.5 votes West |
| `six` | Zero-based winning class in the six-region judge |
| `gap_crow` | American Crow score for the quiet piece |
| `west_gap` | West probability from the call judge on that piece |
| `gap_model` | West probability from the gap judge on that piece |

`nan` means the requisite audio was missing. Only one sensitivity check
assigns a half vote to these rows. The tables contain no original audio,
recording IDs, locations or recordist identities.

## Rebuild from the local corpus

Use a fresh output area for a new run. The scripts use repository-relative
paths from [study.py](study.py). They write private intermediate data below
`data/experiments/0625-region-token/` and one experimental checkpoint under
`crowgpt/results/model-region-0625/`. Training refuses to overwrite that
checkpoint. Draw batches resume against the same split, checkpoint, pins
and seeds. Start a separate run with its own paths and draw ledger if any
of those change. The releases play no part in checkpoint selection.

The inputs are the catalogue, `bouts-6s`, `tokens-6s`, the codec and
finetuned decoder, 0326's local archive settings, extracted clips and
BirdNET fingerprints, the 0331 recording table used by 0349, and 0624's
codec control parts. The corpus and cached models live outside Git.
Package versions, numerical precision and hardware can affect fitting
and sampling. The saved decisions let you check the reported statistics
without relying on identical new draws.

Use the same shell settings as above. Book the card in `GPU-CALENDAR.md`
before the GPU commands. The training and scoring programs report via
`crowgpt.progress.Run`. Run BirdNET in its own CPU process.

```bash
"${cpu[@]}" describe.py
"${cpu[@]}" prepare.py
"${cpu[@]}" real.py
"${cpu[@]}" hear.py real
"${cpu[@]}" calibrate.py
"${cpu[@]}" refits.py --fit
"${cpu[@]}" memorisation.py --build
"${cpu[@]}" check_split.py

"${gpu[@]}" fit.py
"${gpu[@]}" teacher.py
"${gpu[@]}" draw.py
"${gpu[@]}" five.py decode

"${cpu[@]}" hear.py generated
"${cpu[@]}" memorisation.py
"${cpu[@]}" run.py
"${cpu[@]}" refits.py
"${cpu[@]}" hear.py five
"${cpu[@]}" five.py score
"${cpu[@]}" examples.py
```

The last command writes an ungraded, self-contained
`crowgpt/results/model-region-0625/compare.html` locally. The selection
rule is in [DIAGNOSTICS.md](DIAGNOSTICS.md). For a new single request,
see [CrowGPT's CLI and Python examples](../../crowgpt/README.md#region-conditioning-experimental).

## Run the replication

Reuse the split, checkpoint, teachers, controls and overlap indices above.
The GPU is needed only for the first command. The replication writes its
own audio in `data/experiments/0625-region-token/replication/` and reports
in this experiment's `replication/` subdirectory.

```bash
"${gpu[@]}" draw.py --replication
"${cpu[@]}" hear.py replication
"${cpu[@]}" memorisation.py --replication
"${cpu[@]}" run.py --replication
"${cpu[@]}" refits.py --replication
"${cpu[@]}" run.py --replication --replay
```
