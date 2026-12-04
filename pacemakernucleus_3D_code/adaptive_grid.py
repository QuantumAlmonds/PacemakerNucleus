"""Sparse, n-dimensional interval bisection and face-adjacent surface following.

Public results keep the tuple/dictionary checkpoint format. Temporary integer
vertex IDs let adjacent cubes share vertices without constructing a dense grid.
"""
from dataclasses import dataclass
from itertools import product
from operator import index

import numpy as np


class _Lattice:
    def __init__(self, sol_range, num_div, step):
        divisions = tuple(index(n) for n in num_div)
        if step < 0 or not divisions or min(divisions) < 1:
            raise ValueError("Expected positive divisions and a nonnegative refinement step")
        self.shape = tuple((n << index(step)) + 1 for n in divisions)
        self.limits = np.array([size - 1 for size in self.shape], dtype=np.int64)
        self.dimension = len(self.shape)
        bounds = np.asarray(sol_range, dtype=float)
        if bounds.shape != (self.dimension, 2) or not np.isfinite(bounds).all():
            raise ValueError("Provide two finite bounds per grid axis")
        if np.any(bounds[:, 0] == bounds[:, 1]):
            raise ValueError("Each axis must have a nonzero physical extent")
        self.lower = bounds[:, 0]
        self.spacing = (bounds[:, 1] - self.lower) / self.limits
        self.corners = np.array(list(product((0, 1), repeat=self.dimension)))
        stride = 1
        strides = []
        for size in reversed(self.shape):
            strides.append(stride)
            stride *= size
        self.wide = stride > np.iinfo(np.intp).max
        self.strides = np.array(strides[::-1], dtype=object if self.wide else np.intp)
        self.offsets = self.corners @ self.strides

    def ids(self, coordinates):
        if self.wide:
            return coordinates @ self.strides
        return np.ravel_multi_index(coordinates.T, self.shape)

    def axes(self, ids):
        if self.wide:
            return tuple(np.asarray(ids // stride % size, dtype=np.int64)
                         for stride, size in zip(self.strides, self.shape))
        return np.unravel_index(ids, self.shape)


class _Patch:
    """Index shared corners once for coordinate output and cube reconstruction."""

    def __init__(self, lattice, origins, dense_factor=4):
        self.lattice = lattice
        offsets = lattice.offsets
        self.indices = np.empty((len(offsets), len(origins)), dtype=np.intp)
        if len(origins):
            base = origins.min()
            span = int(origins.max() + offsets[-1] - base + 1)
        else:
            base, span = 0, 0
        if not lattice.wide and span <= dense_factor * self.indices.size:
            # Locally dense patches can index directly into a bounded table.
            origins = origins - base
            present = np.zeros(span, dtype=bool)
            for offset in offsets:
                present[origins + offset] = True
            unique = np.flatnonzero(present)
            rank = np.empty(span, dtype=np.intp)
            rank[unique] = np.arange(len(unique))
            for index, offset in enumerate(offsets):
                self.indices[index] = rank[origins + offset]
            unique += base
        else:
            # Disjoint patches may be much farther apart than their total size.
            ids = offsets[:, None] + origins
            unique, inverse = np.unique(ids.ravel(), return_inverse=True)
            self.indices = inverse.reshape(ids.shape)
        self.axes = lattice.axes(unique)
        tuples = zip(*(axis.tolist() for axis in self.axes))
        self.nodes = np.fromiter(tuples, dtype=object, count=len(unique))

    def cubes(self, select=slice(None)):
        return tuple(zip(*(self.nodes[row[select]].tolist() for row in self.indices)))

    def points(self, select):
        coords = np.column_stack([axis[select] for axis in self.axes])
        return coords * self.lattice.spacing + self.lattice.lower, tuple(self.nodes[select])


def _brackets(cube, values, epsilon=np.finfo(float).eps):
    first = values[cube[0]]
    if first > epsilon:
        return any(not values[p] > epsilon for p in cube[1:])
    if first < -epsilon:
        return any(not values[p] < -epsilon for p in cube[1:])
    return True


def initialize(sol_range, num_div):
    lattice = _Lattice(sol_range, num_div, 0)
    origins = np.indices(num_div).reshape(lattice.dimension, -1)
    cubes = _Patch(lattice, np.ravel_multi_index(origins, lattice.shape)).cubes()
    nodes = tuple(dict.fromkeys(node for cube in cubes for node in cube))
    return np.asarray(nodes) * lattice.spacing + lattice.lower, nodes, cubes


def new_iteration(results, nodes_discrete, No_old, Cu, num_div, sol_range, it_step):
    """Bisect cells whose sampled corners bracket zero and request new vertices."""
    values = {tuple(int(i) * 2 for i in node): value for node, value in No_old.items()}
    current = _Lattice(sol_range, num_div, it_step)
    points = np.asarray(nodes_discrete).reshape(-1, current.dimension) * current.spacing + current.lower
    rows = ordered_measurements(points, results)
    values.update(zip(nodes_discrete, rows[:, -1]))
    lattice = _Lattice(sol_range, num_div, it_step + 1)
    origins = [cube[0] for cube in Cu if _brackets(cube, values)]
    parents = np.asarray(origins, dtype=np.int64).reshape(-1, lattice.dimension) * 2
    parent_ids = lattice.ids(parents)
    child_ids = (parent_ids[:, None] + lattice.offsets).ravel()
    # Every vertex having an odd coordinate is new on the doubled lattice.
    patch = _Patch(lattice, child_ids)
    odd = np.zeros(len(patch.nodes), dtype=bool)
    for axis in patch.axes:
        odd |= (axis & 1) != 0
    scaled, discrete = patch.points(odd)
    return scaled, discrete, values, patch.cubes()


def initialize_follow(No, Cu, sol_range, num_div, it_step):
    return new_follow_step(No, Cu, (), sol_range, num_div, it_step)


def new_follow_step(No, Cu_add, Cu_br, sol_range, num_div, it_step):
    """Extend a sampled patch by one layer of face neighbors inside the domain."""
    lattice = _Lattice(sol_range, num_div, it_step)
    seen = {cube[0] for cube in Cu_br}
    boundary = list(Cu_br)
    frontier = []
    for cube in Cu_add:
        if _brackets(cube, No):
            frontier.append(cube[0])
            if cube[0] not in seen:
                seen.add(cube[0])
                boundary.append(cube)

    candidates = _neighbor_ids(lattice, frontier)
    patch = _Patch(lattice, candidates)
    missing = np.fromiter((node not in No for node in patch.nodes), bool, count=len(patch.nodes))
    pending = missing[patch.indices].any(axis=0)
    scaled, discrete = patch.points(missing)
    return scaled, discrete, patch.cubes(pending), tuple(boundary)


def _neighbor_ids(lattice, frontier):
    origins = np.asarray(frontier, dtype=np.int64).reshape(-1, lattice.dimension)
    ids = lattice.ids(origins)
    neighbors = []
    for axis, stride in enumerate(lattice.strides):
        neighbors.append(ids[origins[:, axis] > 0] - stride)
        neighbors.append(ids[origins[:, axis] + 1 < lattice.limits[axis]] + stride)
    return np.unique(np.concatenate(neighbors))


def ordered_measurements(requested, measurements):
    """Match rows [physical coordinates..., value] to the exact requested vertices."""
    rows = np.asarray(measurements, dtype=float)
    requested = np.asarray(requested, dtype=float)
    if rows.shape != (len(requested), requested.shape[1] + 1):
        raise ValueError("Expected one coordinate/value row for each requested vertex")
    if not np.isfinite(rows).all():
        raise ValueError("Measurement coordinates and values must be finite")
    if not len(rows):
        return rows
    # Sort only when a worker delivered a different order; requests from a grid
    # always contain distinct vertices.
    if np.array_equal(requested, rows[:, :-1]):
        return rows
    by_point = {tuple(row[:-1]): row for row in rows}
    if len(by_point) != len(rows):
        raise ValueError("Duplicate measurement coordinates")
    try:
        return np.stack([by_point[tuple(point)] for point in requested])
    except KeyError as missing:
        raise ValueError(f"Missing requested coordinate {missing.args[0]} or unexpected coordinate") from None


@dataclass
class Refinement:
    """All coordinates and cubes refer to level; prior_values uses level - 1."""
    bounds: tuple
    divisions: tuple
    level: int
    coordinates: np.ndarray
    vertices: tuple
    cubes: tuple
    prior_values: dict

    @classmethod
    def start(cls, *, bounds, divisions):
        coordinates, vertices, cubes = initialize(bounds, divisions)
        return cls(tuple(bounds), tuple(divisions), 0, coordinates, vertices, cubes, {})

    def refine(self, measurements):
        coordinates, vertices, values, cubes = new_iteration(
            measurements, self.vertices, self.prior_values, self.cubes,
            self.divisions, self.bounds, self.level)
        return Refinement(self.bounds, self.divisions, self.level + 1, coordinates,
                          vertices, cubes, values)


@dataclass
class Surface:
    """Fixed-resolution frontier. Values are keyed by integer lattice vertex."""
    bounds: tuple
    divisions: tuple
    level: int
    values: dict
    coordinates: np.ndarray
    vertices: tuple
    pending: tuple
    boundary: tuple

    @classmethod
    def from_seed(cls, *, bounds, divisions, level, cube, values):
        lattice = _Lattice(bounds, divisions, level)
        corners = np.asarray(cube)
        if corners.shape != lattice.corners.shape or not np.array_equal(
                corners, corners[0] + lattice.corners):
            raise ValueError("Seed must be one cube in binary corner order")
        if (corners < 0).any() or (corners > lattice.limits).any() or (corners != corners.astype(int)).any():
            raise ValueError("Seed corners must be integer vertices inside the lattice")
        cube = tuple(map(tuple, corners.astype(int).tolist()))
        if any(node not in values for node in cube):
            raise ValueError("Seed requires measurements at all its corners")
        if not all(np.isfinite(value) for value in values.values()):
            raise ValueError("Seed measurements must be finite")
        coords, nodes, pending, boundary = _connected_step(values, (cube,), (), bounds, divisions, level)
        return cls(tuple(bounds), tuple(divisions), level, dict(values), coords, nodes, pending, boundary)

    def advance(self, measurements):
        rows = ordered_measurements(self.coordinates, measurements)
        values = self.values.copy()
        values.update(zip(self.vertices, rows[:, -1]))
        coords, vertices, pending, boundary = _connected_step(
            values, self.pending, self.boundary, self.bounds, self.divisions, self.level)
        return Surface(self.bounds, self.divisions, self.level, values, coords, vertices, pending, boundary)


def _connected_step(values, pending, boundary, bounds, divisions, level):
    """Classify fully sampled neighbors immediately when surface fronts meet."""
    lattice = _Lattice(bounds, divisions, level)
    visited = {cube[0] for cube in boundary}
    found = list(boundary)
    frontier = []
    for cube in pending:
        visited.add(cube[0])
        if _brackets(cube, values):
            found.append(cube)
            frontier.append(cube[0])

    requests = {}
    waiting = []
    while frontier:
        candidates = _neighbor_ids(lattice, frontier)
        origins = zip(*(axis.tolist() for axis in lattice.axes(candidates)))
        unseen = np.fromiter((origin not in visited for origin in origins), bool, count=len(candidates))
        patch = _Patch(lattice, candidates[unseen])
        missing = np.fromiter((node not in values for node in patch.nodes), bool, count=len(patch.nodes))
        needs_samples = missing[patch.indices].any(axis=0)
        requests.update(dict.fromkeys(patch.nodes[missing]))
        incomplete = patch.cubes(needs_samples)
        waiting.extend(incomplete)
        visited.update(cube[0] for cube in incomplete)
        frontier = []
        for cube in patch.cubes(~needs_samples):
            visited.add(cube[0])
            if _brackets(cube, values):
                frontier.append(cube[0])
                found.append(cube)
    nodes = tuple(requests)
    coords = np.asarray(nodes).reshape(-1, lattice.dimension) * lattice.spacing + lattice.lower
    return coords, nodes, tuple(waiting), tuple(found)
