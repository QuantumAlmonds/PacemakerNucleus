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

The adaptive grid module implements interval bisection and surface following using NumPy. To time both algorithms and compare their requested coordinates, frequencies and cubes with the original code, run either command below. The first constructs a planar 3-D patch. The second reads a trusted, completed iteration checkpoint. Both use existing frequencies and time only grid operations.

```bash
python pacemakernucleus_3D_code/benchmark_grid.py --side 32 --repeats 5
python pacemakernucleus_3D_code/benchmark_grid.py --checkpoint "/path/to/post_sim_iteration.pkl"
make test
```

The large-patch stress tests use `--stage bisection --side 160 --repeats 5` and `--stage following --side 128 --repeats 5`. On the local Intel Mac, the original and optimized bisection times were 651.4 s and 0.568 s. Surface following took 194.5 s and 0.117 s, using the faster of two original measurements. Optimized stress-test times are medians of five calls. On the archived iteration-5 checkpoint, a paired run measured 392.5 s and 0.701 s for bisection, and 25.79 s and 0.161 s for following. Workload size and the shape of the sampled region affect the speedup.

Each split operation records a unique batch ID in its checkpoint. Use `sbatch step3.bash BATCH_ID` to pin workers to the printed batch ID when jobs overlap. With no argument, workers use the active batch for that iteration. Pass the timestamp printed by the split step to aggregation. When resuming a batch created with the older code, rerun the split and worker steps from its original pre-split checkpoint. Existing completed checkpoints can be refined directly.
