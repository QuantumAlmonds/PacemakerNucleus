"""Compare a planar 3-D patch with the pre-refactor revision on identical inputs."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import TypedDict, Union, cast
from numpy.typing import ArrayLike
import argparse
import json
import platform
import resource
import sys
import contextlib
import hashlib
import io
import pickle
import subprocess
from pathlib import Path
from itertools import product
from statistics import median
from time import perf_counter

import numpy as np

import adaptive_grid


from adaptive_grid import Bounds, Coordinates, Cubes, Values, Vertices

RefineArgs = tuple[Coordinates, Vertices, Values, Cubes, Sequence[int], Bounds, int]
FollowArgs = tuple[Values, Cubes, Cubes, Bounds, Sequence[int], int]
GridArgs = Union[RefineArgs, FollowArgs]
GridResult = tuple[Coordinates, Vertices, Union[Values, Cubes], Cubes]


class Observation(TypedDict):
    seconds: float
    peak_rss_bytes: int
    digest: str
    requested: int
    cubes: int


# Immutable source blobs from revision b8b21b0, also usable in partial checkouts.
BASELINE = {'new_iteration': '7bdb381a955ca2cccf07febe21cb3ce5a21ade3a',
            'new_follow_step': '1b949cff2be1f768827abffdd70e843ff4a59e34'}


def original(function: str) -> Callable[..., GridResult]:
    root = Path(__file__).resolve().parents[1]
    archives = {'new_iteration': 'discovery_3D_iteration_sims/New_iteration_test.py',
                'new_follow_step': 'discovery_3D_surface_following_sims/New_follow_step.py'}
    archive = root / archives[function]
    if archive.is_file():
        source = archive.read_bytes()
        if function == 'new_follow_step':
            source = source.replace(b'\r\n', b'\n').rstrip(b'\n') + b'\n\n'
        header = f'blob {len(source)}\0'.encode()
        if hashlib.sha1(header + source).hexdigest() != BASELINE[function]:
            raise ValueError(f'Unexpected baseline source in {archive}')
    else:
        source = subprocess.check_output(['git', 'cat-file', 'blob', BASELINE[function]], cwd=root)
    namespace: dict[str, object] = {}
    exec(compile(source, function, 'exec'), namespace)
    return cast(Callable[..., GridResult], namespace[function])


def timed(function: Callable[..., GridResult], args: GridArgs) -> tuple[float, GridResult]:
    with contextlib.redirect_stdout(io.StringIO()):
        start = perf_counter()
        result = function(*args)
        seconds = perf_counter() - start
    return seconds, result


def planar_patch(stage: str, side: int) -> GridArgs:
    divisions = [side, side, 3]
    bounds = [(0, n) for n in divisions]
    corners = list(product(range(2), repeat=3))
    cubes = tuple(tuple((x+a, y+b, 1+c) for a,b,c in corners)
                  for x,y in product(range(side), repeat=2))
    samples: Values = {node: (80. if node[2] == 1 else -1e-15) for cube in cubes for node in cube}
    if stage == 'bisection':
        results = np.column_stack((list(samples), list(samples.values())))
        return results, tuple(samples), {}, cubes, divisions, bounds, 0
    return samples, cubes, (), bounds, divisions, 0


def checkpoint_patch(stage: str, path: Path) -> GridArgs:
    with path.open('rb') as stream:
        iteration = pickle.load(stream)
    results, nodes, previous, cubes, divisions, bounds, step = iteration.give_shapes()
    if stage == 'bisection':
        return results, nodes, previous, cubes, divisions, bounds, step
    if hasattr(iteration, 'Cu_add'):
        samples = previous.copy()
        samples.update(zip(nodes, results[:, -1]))
        return samples, iteration.Cu_add, cubes, bounds, divisions, step
    samples = {tuple(2 * i for i in node): f for node, f in previous.items()}
    samples.update(zip(nodes, results[:, -1]))
    return samples, cubes, (), bounds, divisions, step


def fingerprint(stage: str, result: GridResult) -> str:
    """Hash canonical numerical outputs after timing, retaining cell corner order."""
    scaled, nodes, third, cubes = result
    digest = hashlib.sha256()

    def include(array: ArrayLike) -> None:
        data = np.asarray(array, dtype="<f8")
        digest.update(str(data.shape).encode())
        digest.update(data.tobytes())

    if nodes:
        rows = np.column_stack((nodes, scaled))
        include(rows[np.lexsort(np.asarray(nodes).T[::-1])])
    if stage == "bisection":
        assert isinstance(third, dict)
        include([(*key, third[key]) for key in sorted(third)])
    else:
        include(sorted(third))
    include(sorted(cubes))
    return digest.hexdigest()


def inputs(options: argparse.Namespace, stage: str) -> GridArgs:
    if options.checkpoint:
        return checkpoint_patch(stage, options.checkpoint)
    if options.fixture:
        fixture = json.loads(options.fixture.read_text())
        bounds, div = fixture["bounds"], fixture["divisions"]
        scaled, nodes, cubes = adaptive_grid.initialize(bounds, div)
        samples = {tuple(row[:-1]): row[-1] for row in fixture["samples"]}
        values = {p: samples[tuple(x)] for p, x in zip(nodes, scaled)}
        if stage == "bisection":
            return np.column_stack((scaled, list(values.values()))), nodes, {}, cubes, div, bounds, 0
        return values, cubes, (), bounds, div, 0
    return planar_patch(stage, options.side)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--checkpoint", type=Path)
    source.add_argument("--fixture", type=Path)
    parser.add_argument("--side", type=int, default=32)
    parser.add_argument("--stage", choices=["bisection", "following", "both"], default="both")
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--baseline-repeats", type=int, default=3)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--worker", choices=["baseline", "optimized"], help=argparse.SUPPRESS)
    options = parser.parse_args()
    if min(options.side, options.repeats, options.baseline_repeats) < 1:
        parser.error("counts must be positive")
    if options.worker:
        args = inputs(options, options.stage)
        name = "new_iteration" if options.stage == "bisection" else "new_follow_step"
        function = original(name) if options.worker == "baseline" else getattr(adaptive_grid, name)
        elapsed, result = timed(function, args)
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        print(json.dumps(dict(seconds=elapsed, peak_rss_bytes=peak if sys.platform == "darwin" else peak*1024,
                              digest=fingerprint(options.stage, result), requested=len(result[1]),
                              cubes=len(args[3] if options.stage == "bisection" else args[1]))))
        return
    stages: dict[str, object] = {}
    report = dict(platform=platform.platform(), processor=platform.processor(), python=platform.python_version(),
                  numpy=np.__version__, source=str(options.fixture or options.checkpoint or f"plane-{options.side}"),
                  stages=stages)
    for stage in (["bisection", "following"] if options.stage == "both" else [options.stage]):
        observations: dict[str, list[Observation]] = {}
        for engine, count in (("baseline", options.baseline_repeats), ("optimized", options.repeats)):
            cmd = [sys.executable, __file__, "--worker", engine, "--stage", stage, "--side", str(options.side)]
            if options.checkpoint:
                cmd += ["--checkpoint", str(options.checkpoint)]
            if options.fixture:
                cmd += ["--fixture", str(options.fixture)]
            observations[engine] = []
            for trial in range(1, count + 1):
                print(f"{stage} {engine} {trial}/{count} started", flush=True)
                row = json.loads(subprocess.check_output(cmd))
                observations[engine].append(row)
                print(f"  {row['seconds']:.4f} s, peak {row['peak_rss_bytes'] / 2**20:.1f} MiB", flush=True)
        if len({r["digest"] for group in observations.values() for r in group}) != 1:
            raise ValueError(f"Output equivalence failed for {stage}")
        speedup = (median(r["seconds"] for r in observations["baseline"]) /
                                   median(r["seconds"] for r in observations["optimized"]))
        stages[stage] = {**observations, "speedup": speedup}
        print(f"{stage}: {speedup:.1f}x", flush=True)
        if options.output:
            options.output.parent.mkdir(parents=True, exist_ok=True)
            options.output.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
