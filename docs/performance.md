# Grid performance

The archived iteration-5 checkpoint contains 38,032 cells to inspect for
bisection. The original implementation repeatedly concatenates growing tuples
and searches them for duplicate vertices. The optimized kernel assigns lattice
IDs, indexes shared corners, and builds arrays of neighboring cells in batches.

For the local replication, each baseline and optimized observation runs in its
own Python process. Only the grid call is timed. Peak RSS is the process
high-water mark through the end of that call and includes the interpreter,
imports and input. It is sampled before output normalization. Frequency maps,
physical-to-integer coordinate pairings and cube corners are canonicalized
outside the timer and hashed; the harness rejects disagreement. The measured
following kernel uses the historical scheduling convention so the outputs are
directly comparable. The public single-seed follower additionally checks fully
sampled neighbors where two fronts meet.

## Reproduction

Use the same NumPy version with a full Git clone. Run the short fixture
benchmark from the README. The large archived pickle is external to the clean
clone; use a trusted copy of the named checkpoint for that run.

```bash
python pacemakernucleus_3D_code/benchmark_grid.py --checkpoint "$CHECKPOINT" --output build/archive.json
python pacemakernucleus_3D_code/benchmark_grid.py --stage bisection --side 160 --output build/bisection.json
python pacemakernucleus_3D_code/benchmark_grid.py --stage following --side 128 --output build/following.json
python pacemakernucleus_3D_code/benchmark_index.py --output build/index.json
```

The harness uses three baseline runs and five optimized runs by default. Large
baseline repetitions can take tens of minutes. Timings cover grid operations.
NEURON simulation, file I/O, and verification are outside the timed region.

## Measurements

Intel x86-64 Mac (2.3 GHz, 8 physical cores, 16 logical CPUs, 16 GiB memory), Python 3.9.6 and NumPy 2.0.2. Each entry is a median across independent processes. Other workloads shared the machine during the long runs; wall times include scheduling variability. Process high-water marks are in MiB. The host wall clock jumped during the 160×160 test. Its reported measurements use the workers’ monotonic timers. The linked JSON files contain every observation.

| Workload | Stage | Original s | Optimized s | Speedup | Original / optimized MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| [Archived iteration 5](../evidence/iteration-5.json) | bisection | 377.43 | 0.39816 | 947.9× | 376.6 / 284.3 |
| [Archived iteration 5](../evidence/iteration-5.json) | following | 51.893 | 0.2034 | 255.1× | 284.6 / 254.9 |
| [Archived coarse fixture](../evidence/coarse-grid.json) | bisection | 0.0048595 | 0.00069506 | 7.0× | 22.3 / 21.9 |
| [Archived coarse fixture](../evidence/coarse-grid.json) | following | 0.0062169 | 0.00055285 | 11.2× | 22.4 / 22.1 |
| [32×32 patch](../evidence/planar-32.json) | bisection | 0.68142 | 0.015422 | 44.2× | 39.8 / 26.7 |
| [32×32 patch](../evidence/planar-32.json) | following | 0.66656 | 0.0072156 | 92.4× | 32.5 / 23.6 |
| [128×128 patch](../evidence/planar-128.json) | following | 283.53 | 0.078082 | 3631.1× | 195.0 / 55.8 |
| [160×160 patch](../evidence/planar-160.json) | bisection | 520.85 | 0.4686 | 1111.5× | 372.7 / 162.8 |

## Choosing a dense lookup table

The kernel compares the span of packed vertex IDs with the number of corner references. Dense lookup allocates auxiliary tables proportional to the span. The sparse path sorts and deduplicates the referenced IDs. A factor of four bounds the auxiliary tables; it is an engineering heuristic.

| Layout | Span / corner count | Factor | Method | Median ms | Median MiB |
| --- | ---: | ---: | --- | ---: | ---: |
| compact | 0.14 | 0 | sparse | 13.2 | 29.6 |
| compact | 0.14 | 2 | dense | 4.8 | 24.5 |
| compact | 0.14 | 4 | dense | 5.2 | 24.4 |
| compact | 0.14 | 8 | dense | 5.4 | 24.4 |
| separated | 3.77 | 0 | sparse | 7.2 | 25.2 |
| separated | 3.77 | 2 | sparse | 7.3 | 25.3 |
| separated | 3.77 | 4 | dense | 3.2 | 22.7 |
| separated | 3.77 | 8 | dense | 3.3 | 22.7 |
| distant | 7.39 | 0 | sparse | 7.3 | 25.5 |
| distant | 7.39 | 2 | sparse | 7.4 | 25.3 |
| distant | 7.39 | 4 | sparse | 7.4 | 25.0 |
| distant | 7.39 | 8 | dense | 3.7 | 23.1 |

At a ratio of 3.77 the default selects dense indexing and reduced wall time on this machine. At the more distant layout a factor of eight can still pay off. These patches do not establish a universally optimal threshold. [Raw cutoff observations](../evidence/index-cutoff.json)
