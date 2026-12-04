"""Regression checks for bisection and face-connected surface following."""
from itertools import product
from pathlib import Path
import tempfile
import unittest

import numpy as np

from interval_grid import Refinement, Surface, initialize, initialize_follow, new_follow_step, new_iteration
from interval_grid.circle_example import run


class GridTests(unittest.TestCase):
    def test_coordinate_validation(self):
        grid = Refinement.start(bounds=[(-1, 1)], divisions=[2])
        rows = np.column_stack((grid.coordinates, [-1, -1, 1]))
        expected = grid.refine(rows)
        actual = grid.refine(rows[::-1])
        self.assertEqual(expected.prior_values, actual.prior_values)
        self.assertEqual(expected.cubes, actual.cubes)
        for invalid in (rows[[0, 0, 2]], rows[:2], rows + [10, 0],
                        rows * [1, np.nan], np.array([[0.], [1.], [2.]])):
            with self.assertRaises(ValueError):
                grid.refine(invalid)

    def test_seed_measurements(self):
        cube = ((0,), (1,))
        for values in ({(0,): -1}, {(0,): -1, (1,): np.nan}):
            with self.assertRaises(ValueError):
                Surface.from_seed(bounds=((0, 1),), divisions=(1,), level=0,
                                  cube=cube, values=values)

    def test_single_seed_matches_circle_oracle(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "circle.svg"
            run(path)
            self.assertEqual(path.read_bytes(), (Path(__file__).resolve().parents[1] /
                                                 "docs/circle.svg").read_bytes())

    def test_refines_only_crossing_cells(self):
        for dimension in (1, 2, 3, 4):
            divisions = [2] * dimension
            bounds = [(-1., 1.)] * dimension
            scaled, nodes, cubes = initialize(bounds, divisions)
            freq = np.where(scaled[:, 0] < 0, -1e-15, 80.)
            for step in range(2):
                result = np.column_stack((scaled, freq))
                old_values = {} if step == 0 else values
                scaled, nodes, values, cubes = new_iteration(result, nodes, old_values,
                                                             cubes, divisions, bounds, step)
                expected_origins = set(product(range(2), *[range(2 ** (step+2))] * (dimension-1)))
                if step:
                    expected_origins = {tuple([p[0]+2, *p[1:]]) for p in expected_origins}
                self.assertEqual({c[0] for c in cubes}, expected_origins)
                np.testing.assert_allclose(scaled, np.asarray(nodes) / 2 ** (step+1) - 1)
                self.assertEqual(len(nodes), len(set(nodes)))
                freq = np.where(scaled[:, 0] < 0, -1e-15, 80.)

    def test_follow_reaches_both_edges(self):
        bounds, divisions = [(0, 3), (0, 5)], [3, 5]
        _, _, cubes = initialize(bounds, divisions)
        seed = next(cube for cube in cubes if cube[0] == (1, 2))
        values = {p: 1 if p[0] > 1 else -1 for p in seed}
        _, nodes, pending, boundary = initialize_follow(values, [seed], bounds, divisions, 0)
        while nodes:
            self.assertTrue(set(nodes).isdisjoint(values))
            values.update({p: 1 if p[0] > 1 else -1 for p in nodes})
            _, nodes, pending, boundary = new_follow_step(values, pending, boundary, bounds, divisions, 0)
        self.assertEqual({cube[0] for cube in boundary}, {(1,y) for y in range(5)})
        self.assertEqual(pending, ())

    def test_sparse_domain_larger_than_machine_word(self):
        corner = 65000
        cube = tuple(tuple(corner + i for i in offset)
                     for offset in product(range(2), repeat=4))
        values = {p: (-1 if p[0] == corner else 1) for p in cube}
        scaled, nodes, pending, boundary = initialize_follow(
            values, (cube,), [(0, 65536)] * 4, [65536] * 4, 0)
        self.assertEqual(boundary, (cube,))
        self.assertEqual(len(pending), 8)
        np.testing.assert_array_equal(scaled, nodes)

    def test_no_boundary(self):
        scaled, nodes, cubes = initialize([(0, 1)], [2])
        result = np.column_stack((scaled, np.ones(len(nodes))))
        scaled, nodes, _, cubes = new_iteration(result, nodes, {}, cubes, [2], [(0,1)], 0)
        self.assertEqual((scaled.shape, nodes, cubes), ((0,1), (), ()))
