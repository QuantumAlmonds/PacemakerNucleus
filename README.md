# Pacemaker Nucleus

This project maps the boundary of sustained oscillations in a simulated neural network. Interval bisection refines the grid where neighboring samples differ in sign. Surface following extends that boundary at the final grid resolution.

On the archived iteration-5 workload, **interval bisection ran 948× faster and surface following ran 255× faster** than the original implementation. These timings cover the grid calculations after simulation results are available. [Benchmark measurements and output checks](docs/performance.md)

## Try the grid in one minute

With Python 3.9–3.13 and Make available, run these commands from the checkout.
The timed example starts after NumPy is installed.

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements-grid.txt
make example
make grid-test
```

Open `build/circle.svg`. Blue squares are sampled cells that cross zero. The brown
line is the exact unit circle. The example compares the recovered cells with an
independent scan of the entire final lattice.

![Crossing cells and exact unit circle](docs/circle.svg)

For Python 3.9–3.12, substitute your interpreter for `python3.13`. The grid requirements select the matching NumPy version.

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
biological calibration is undocumented. For one archived crossing, we held each of ten wiring realizations fixed while varying the potassium reversal potential. At −100 and −87.5 mV, none met the oscillation criterion. At −75 mV, all ten did. This check covers one edge of the parameter grid. [Paired wiring experiment](docs/wiring.md)

### Cross-sections of the oscillation boundary

Interval bisection narrows the search to parameter combinations where neighboring samples differ on the sustained-oscillation criterion. These plots slice the sampled boundary at fixed potassium conductances. Each curve shows how the boundary varies with the potassium reversal potential ($E_K$). Color gives the simulated oscillation frequency in hertz. [Original figures on master](https://github.com/QuantumAlmonds/PacemakerNucleus/blob/b8b21b0f64af9015e8ebf87be766d2b1299e349e/README.md#example-surface)

| (a) Fixed pacemaker conductance | (b) Fixed relay conductance |
| --- | --- |
| ![Vertical slices tracing relay conductance against potassium reversal potential at several fixed pacemaker conductances](docs/figures/pacemaker-conductance-section.png) | ![Horizontal slices tracing pacemaker conductance against potassium reversal potential at several fixed relay conductances](docs/figures/relay-conductance-section.png) |

## Repository guide

| Location | Purpose |
| --- | --- |
| [Adaptive grid](interval_grid/) | NumPy implementation of interval bisection and surface following |
| [Grid tests](interval_grid/test_grid.py) and [circle example](interval_grid/circle_example.py) | Exercise the grid with analytic fields and NumPy |
| [Network](network_simulation/network.py) and [detector](network_simulation/oscillation.py) | NEURON simulation and oscillation classification |
| [Cluster workflow](docs/discovery-workflow.md) | Discovery setup, Slurm job sequence, checkpoints, and plotting |
| [Workflow tests](network_simulation/test_adaptive_workflow.py) | Checkpoint and simulation regression tests |
| [Benchmark](network_simulation/benchmark_grid.py) | Compare grid operations against the original implementation |
| [Network analysis](analysis/) | Exploratory analysis and plotting scripts |

## Local Python environment and grid benchmarks

From the repository root, create the environment and build the HalfGap mechanism for this machine.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p .venv/share/pacemaker
(cd .venv/share/pacemaker && nrnivmodl ../../../network_simulation/HalfGap.mod)
```

The setup commands use Python 3.13.2. To confirm the interpreter, run `.venv/bin/python --version`. Set `PACEMAKER_ROOT` to select the directory for simulation checkpoints. The default is the original Discovery scratch directory.

Run the full regression suite with `make test`. To check the simulation, grid, and analysis type hints on Python 3.13.2, install `mypy==1.18.2` in the environment and run `make typecheck`. Run the single-worker checkpoint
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
.venv/bin/python network_simulation/benchmark_grid.py --fixture examples/fixtures/coarse-grid.json
```

The fixture includes 80 archived measurements and their provenance. Benchmarks
read pinned baseline source blobs from Git history; shallow clones and source
ZIP downloads may omit those objects. See the [grid API](docs/grid-api.md) for
coordinate conventions and the distinction between historical frontier scheduling
and the public connected-surface interface.
