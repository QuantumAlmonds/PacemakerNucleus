"""Compare a planar 3-D patch with the pre-refactor revision on identical inputs."""
import argparse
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


# Immutable source blobs from revision b8b21b0, also usable in partial checkouts.
BASELINE = {'new_iteration': '7bdb381a955ca2cccf07febe21cb3ce5a21ade3a',
            'new_follow_step': '1b949cff2be1f768827abffdd70e843ff4a59e34'}


def original(function):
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
    namespace = {}
    exec(compile(source, function, 'exec'), namespace)
    return namespace[function]


def timed(function, args):
    with contextlib.redirect_stdout(io.StringIO()):
        start = perf_counter()
        result = function(*args)
        seconds = perf_counter() - start
    return seconds, result


def planar_patch(stage, side):
    divisions = [side, side, 3]
    bounds = [(0, n) for n in divisions]
    corners = list(product(range(2), repeat=3))
    cubes = tuple(tuple((x+a, y+b, 1+c) for a,b,c in corners)
                  for x,y in product(range(side), repeat=2))
    samples = {node: (80. if node[2] == 1 else -1e-15) for cube in cubes for node in cube}
    if stage == 'bisection':
        results = np.column_stack((list(samples), list(samples.values())))
        return results, tuple(samples), {}, cubes, divisions, bounds, 0
    return samples, cubes, (), bounds, divisions, 0


def checkpoint_patch(stage, path):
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


def compare(stage, args, label, repeats):
    function = 'new_iteration' if stage == 'bisection' else 'new_follow_step'
    durations = []
    for run in range(repeats):
        elapsed, actual = timed(getattr(adaptive_grid, function), args)
        durations.append(elapsed)
        if run + 1 < repeats:
            del actual
    fast = median(durations)
    slow, expected = timed(original(function), args)
    # Ordering may differ. Compare physical coordinates paired to each vertex,
    # all cube corner tuples, the frequency map and the accumulated boundary.
    assert all(len(a) == len(b) for a, b in zip(actual, expected))
    assert dict(zip(actual[1], map(tuple, actual[0]))) == dict(zip(expected[1], map(tuple, expected[0])))
    if stage == 'bisection':
        assert actual[2] == expected[2]
    else:
        assert set(actual[2]) == set(expected[2])
    assert set(actual[3]) == set(expected[3])
    print(f'{stage} {label}: {slow:.4f}s -> {fast:.4f}s ({slow/fast:.1f}x)', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--checkpoint', type=Path, help='trusted completed iteration pickle')
    parser.add_argument('--side', type=int, default=32)
    parser.add_argument('--stage', choices=['bisection', 'following', 'both'], default='both')
    parser.add_argument('--repeats', type=int, default=1,
                        help='number of optimized runs to take the median of (baseline runs once)')
    options = parser.parse_args()
    if options.repeats < 1 or options.side < 1:
        parser.error('--repeats and --side must be positive')
    for stage in (['bisection', 'following'] if options.stage == 'both' else [options.stage]):
        if options.checkpoint:
            compare(stage, checkpoint_patch(stage, options.checkpoint), options.checkpoint.name, options.repeats)
        else:
            compare(stage, planar_patch(stage, options.side), f'{options.side}x{options.side}', options.repeats)
