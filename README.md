# Pacemaker Nucleus

This project maps the boundary of sustained oscillations in a simulated neural network. Interval bisection refines the grid where neighboring samples differ in sign. Surface following extends that boundary at the final grid resolution.

## Try the grid in one minute

With Python 3.9–3.12 and Make available, run these commands from the checkout.
The timed example starts after NumPy is installed.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install numpy==2.0.2
make example
make grid-test
```

Open `build/circle.svg`. Blue squares are sampled cells that cross zero. The brown
line is the exact unit circle. The example compares the recovered cells with an
independent scan of the entire final lattice.

![Crossing cells and exact unit circle](docs/circle.svg)

## What does the boundary mean?

Each point specifies a potassium reversal potential and two maximum potassium
conductances. For that point the historical simulation draws connections among
87 pacemaker and 20 relay cells. The detector selects the fastest somatic spike
train from each population using its final interspike interval. Both trains must
still be firing near the end of the simulation, and their rates must agree within
the configured relative tolerance of 50%. A positive result records the relay
rate in hertz. A small negative sentinel marks failure to meet the criterion.

A crossing cell contains neighboring parameter samples with different labels.
Historically, neighboring samples could also have different wiring. The mapped
boundary therefore describes the observed classifications under that sampling
procedure. A label change alone cannot establish a parameter threshold for a
particular fixed network or estimate an oscillation probability. The fastest-cell
rule and tolerance are operational choices inherited from the detector; their
biological calibration is undocumented. A [paired wiring experiment](docs/wiring.md)
examines the sensitivity of one archived crossing by holding each wiring realization
fixed across three coordinates.

## Repository guide

| Location | Purpose |
| --- | --- |
| [Adaptive grid](pacemakernucleus_3D_code/adaptive_grid.py) | NumPy implementation of interval bisection and surface following |
| [Network](pacemakernucleus_3D_code/network.py) and [detector](pacemakernucleus_3D_code/oscillation.py) | NEURON simulation and oscillation classification |
| [Cluster workflow](docs/discovery-workflow.md) | Discovery setup, Slurm job sequence, checkpoints, and plotting |
| [Workflow tests](pacemakernucleus_3D_code/test_adaptive_workflow.py) | Grid, checkpoint, and simulation regression tests |
| [Benchmark](pacemakernucleus_3D_code/benchmark_grid.py) | Compare grid operations against the original implementation |
| [Laptop analysis](laptop/) | Exploratory analysis and plotting scripts |

## Local Python environment and grid benchmarks

From the repository root, create the environment and build the HalfGap mechanism for this machine.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p .venv/share/pacemaker
(cd .venv/share/pacemaker && nrnivmodl ../../../pacemakernucleus_3D_code/HalfGap.mod)
```

The pinned packages were tested with Python 3.9.6. Set `PACEMAKER_ROOT` to select the directory for simulation checkpoints. The default is the original Discovery scratch directory.

Run the full regression suite with `make test`. Run the single-worker checkpoint
workflow with `.venv/bin/python tools/smoke_workflow.py`. On the cluster each
split operation emits a checkpoint and immutable batch ID; the
[Slurm submission guide](docs/discovery-workflow.md) shows how to pass both
through a run via receipts.

## Performance

On the archived iteration-5 workload, median bisection time fell from 377.4 s to 0.398 s.
Median surface-following time fell from 51.9 s to 0.203 s. The algorithm indexes shared vertices once and assembles neighboring cells in
batches. The [performance report](docs/performance.md) gives the independent-process
replications, peak memory, output checks, and limits of the dense-index heuristic.

Run a small archived workload on any full Git clone:

```bash
.venv/bin/python pacemakernucleus_3D_code/benchmark_grid.py --fixture examples/fixtures/coarse-grid.json
```

The fixture includes 80 archived measurements and their provenance. Benchmarks
read pinned baseline source blobs from Git history; shallow clones and source
ZIP downloads may omit those objects. See the [grid API](docs/grid-api.md) for
coordinate conventions and the distinction between historical frontier scheduling
and the public connected-surface interface.
