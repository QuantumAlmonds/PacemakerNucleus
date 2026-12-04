# Run on a Slurm cluster

From the repository root, activate a Python environment with NumPy, Matplotlib,
an MPI-enabled NEURON and the compiled HalfGap mechanism. Confirm that the
cluster's MPI launcher matches the NEURON build. The submitting environment is
inherited by the jobs. Set the working directory to a writable run-specific
location on shared storage.

```bash
export PACEMAKER_ROOT="/scratch/$USER/pacemaker/run-01"
submit() { python pacemakernucleus_3D_code/workflow.py "$@"; }
submit init --receipt run/init.json
submit split --input-receipt run/init.json --splits 8 --receipt run/split.json
submit work --input-receipt run/split.json
submit aggregate --input-receipt run/split.json --receipt run/complete.json
submit refine --input-receipt run/complete.json --receipt run/next.json
```

Each command waits for the submitted job. Initialization emits the coarse
checkpoint. Splitting emits a new checkpoint and a batch ID. Workers read the
immutable assignments in that batch. Aggregation validates every coordinate
and emits a completed checkpoint. Refinement emits the input to the next split
and increments the level in its receipt. The Python entry points remain available
for installations with an existing scheduler integration.

To recover a failed worker, read its log under `$PACEMAKER_ROOT/logs`, resolve
the failure, rerun just that task, then repeat aggregation against the same split
receipt. Split IDs start at zero.

```bash
submit work --input-receipt run/split.json --task 2
submit aggregate --input-receipt run/split.json --receipt run/complete.json
```

For surface following, initialize from the completed level and the immediately
refined checkpoint. The refined checkpoint carries the sampled values for the
previous level. To continue on a single allocation, pass the emitted checkpoint
to `finish`. For a larger frontier, split, run workers, aggregate, and use
`follow` in place of `refine` until the frontier is small enough.

```bash
refined=$(python -c 'import json; print(json.load(open("run/next.json"))["checkpoint"])')
submit seed --input-receipt run/complete.json --refined-checkpoint "$refined" --receipt run/seed.json
submit finish --input-receipt run/seed.json
```

The final checkpoint is `finalized_surface.pkl` inside the selected iteration
directory. To inspect a submission without a cluster or checkpoint, use

```bash
submit work --iteration 2 --splits 4 --batch example --dry-run
```

The `.bash` templates carry the historical Discovery partition names and CPU/time
allocations. Adapt those resource requests to local policy. The grid and worker
protocol have a local single-worker smoke test. Live multi-rank results require
access to a configured cluster.
