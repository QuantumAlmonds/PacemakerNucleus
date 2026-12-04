"""Regression checks for the adaptive grid, split protocol and simulation readouts."""
from itertools import product
from pathlib import Path
import os
import pickle
import tempfile
import unittest
from unittest.mock import Mock, patch

import numpy as np

from adaptive_grid import initialize, initialize_follow, new_follow_step, new_iteration
from FileTree import FileTree
from Iteration import Iteration
from oscillation import oscillation_frequency
from split_batch import collect_results, write_pickle


class GridTests(unittest.TestCase):
    def test_coordinate_validation(self):
        from adaptive_grid import Refinement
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
        from adaptive_grid import Surface
        cube = ((0,), (1,))
        for values in ({(0,): -1}, {(0,): -1, (1,): np.nan}):
            with self.assertRaises(ValueError):
                Surface.from_seed(bounds=((0, 1),), divisions=(1,), level=0,
                                  cube=cube, values=values)

    def test_single_seed_matches_circle_oracle(self):
        from circle_example import run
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


class WorkflowTests(unittest.TestCase):
    def test_split_cycles_and_partial_resume(self):
        with tempfile.TemporaryDirectory() as root:
            tree = FileTree()
            tree.root_0 = root
            tree._create_iterations(0, [0], False)
            tree._create_iterations(0, [0], False)
            dirs = [Path(tree.get_splits_num_dir(0, 0, i)) for i in range(2)]
            result_dirs = [Path(tree.get_split_results_dir(0, 0, i)) for i in range(2)]
            scaled, nodes, cubes = initialize([(0,1)], [3])
            it = Iteration('test', [(0,1)], [3], 0, scaled, nodes, cubes, {})
            it.file_tree = tree
            previous_cycle = None
            for count in (3, 1):
                it.do_split(dirs, 2, count)
                self.assertNotEqual(previous_cycle, it.split_cycle)
                previous_cycle = it.split_cycle
                with self.assertRaises(FileNotFoundError):
                    collect_results(it, result_dirs)
                for i, directory in enumerate(dirs):
                    with (directory / it.split_cycle / f'split_{i}.pkl').open('rb') as stream:
                        chunk = pickle.load(stream)
                    rows = np.column_stack((chunk, np.ones(len(chunk))))
                    path = result_dirs[i] / it.split_cycle / f'results_{i}.pkl'
                    write_pickle(path, rows)
                first = result_dirs[0] / it.split_cycle / 'results_0.pkl'
                with first.open('rb') as stream:
                    good = pickle.load(stream)
                wrong = good.copy()
                wrong[0,0] += 1
                write_pickle(first, wrong)
                with self.assertRaises(ValueError):
                    collect_results(it, result_dirs)
                write_pickle(first, good)
                collect_results(it, result_dirs)
            np.testing.assert_array_equal(it.results[:, :-1], scaled)

    def test_checkpoint_selection(self):
        from checkpoint_io import load_checkpoint
        with tempfile.TemporaryDirectory() as root:
            for name in ("sample.pkl", "older-sample.pkl"):
                write_pickle(Path(root) / name, name)
            self.assertEqual(load_checkpoint(root, "sample.pkl"), "sample.pkl")
            self.assertEqual(load_checkpoint(root, "older"), "older-sample.pkl")
            with self.assertRaisesRegex(ValueError, "found 2"):
                load_checkpoint(root, "sample")
            with self.assertRaisesRegex(ValueError, "found 0"):
                load_checkpoint(root, "missing")

    def test_terminal_manual_checkpoint_keeps_new_cube(self):
        from gen_follow_step import gen_new_it
        from Iteration_Follow import Iteration as FollowIteration
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, {'PACEMAKER_ROOT': root}):
            bounds, divisions = [(0., 1.)], [1]
            scaled, nodes, cubes = initialize(bounds, divisions)
            checkpoint = FollowIteration('terminal', bounds, divisions, 0, scaled[1:],
                                         nodes[1:], (), cubes, {nodes[0]: 80.})
            checkpoint.results = np.array([[1., -1e-15]])
            directory = Path(checkpoint.file_tree.get_its_num_dir(0, 0))
            write_pickle(directory / 'input.pkl', checkpoint)
            gen_new_it('input.pkl', 0, True)
            with next(directory.glob('*_pre_*.pkl')).open('rb') as stream:
                completed = pickle.load(stream)
            self.assertEqual(completed.Cu, cubes)
            self.assertEqual(len(completed.nodes_scaled), 0)

    def test_detector(self):
        def cell(times):
            return Mock(give_spikes=lambda: (times, (), ()))
        silent = cell([])
        self.assertEqual(oscillation_frequency([cell([90,100])] + [silent]*86,
                                               [cell([90,100])] + [silent]*19, 100), 100)
        self.assertEqual(oscillation_frequency([cell([25,50,75,100])],
                                               [cell([25,50,75,100])], 100), 40)
        self.assertLess(oscillation_frequency([cell([5,15])], [cell([90,100])], 100), 0)

    def test_both_voltage_traces(self):
        from PN_Modeling import PacemakerCell, RelayCell, h
        for cell_type in (PacemakerCell, RelayCell):
            pars = [-90, 50, -70, .5, .02, .001, 5]
            cell = cell_type(pars, pars, 0)
            h.finitialize(-65)
            h.fadvance()
            self.assertGreater(len(cell.axon_v), 0)
            self.assertEqual(len(cell.soma_v), len(cell.axon_v))


if __name__ == '__main__':
    unittest.main()
