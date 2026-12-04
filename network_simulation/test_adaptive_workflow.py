"""Regression checks for the split protocol and simulation readouts."""
from pathlib import Path
import os
import pickle
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

import numpy as np

from adaptive_grid import initialize
from FileTree import FileTree
from Iteration import Iteration
from oscillation import oscillation_frequency
from split_batch import collect_results, write_pickle


class WorkflowTests(unittest.TestCase):
    def test_network_import_from_checkout_root(self):
        subprocess.run(
            [sys.executable, "-E", "-c", "from network_simulation.network import network_func"],
            cwd=Path(__file__).resolve().parents[1],
            check=True,
        )

    def test_historical_grid_class_paths(self):
        from interval_grid import Refinement, Surface

        # Protocol 0 GLOBAL records store the defining module and class by name.
        for module in ("adaptive_grid", "network_simulation.adaptive_grid", "pacemakernucleus_3D_code.adaptive_grid"):
            for cls in (Refinement, Surface):
                record = f"c{module}\n{cls.__name__}\n.".encode("ascii")
                self.assertIs(pickle.loads(record), cls)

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
