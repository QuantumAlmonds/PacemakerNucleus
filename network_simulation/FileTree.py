"""Directory layout used by cluster jobs and stored in historical checkpoints."""
from __future__ import annotations

from collections.abc import Iterable

import os


class FileTree:
    """Resolve iteration, split, and result paths relative to the simulation root."""

    def __init__(self) -> None:
        # Root directories
        self.root_0 = os.environ.get("PACEMAKER_ROOT", "/scratch/hartman.da/network_simulations_3D")
        self.root_1 = self.root_0
        self.follow_dir = "/follow"
        # One dir below root
        self.its_dir = "/iterations"
        self.its_prefix = "/iteration_"
        self.frequencies_text = "/aggregated_frequencies"
        # Two dirs below root
        self.pickled_dicts_dir = "/pickled_simulation_objects"
        self.tarred_simulations_dir = "/tarred_simulation_objects"
        self.splits_dir = "/splits"
        self.splits_prefix = "/split_"
        self.results_dir = "/results_array"
        self.results_prefix = "/result_"

    # Utility Functions
    def create_tree(self) -> None:
        self._create_iterations(0, range(7), False)

    def create_follow_tree(self, root: int) -> None:
        self._create_iterations(root, range(7, 27), True)

    def _create_iterations(self, root: int, iterations: Iterable[int], follow: bool) -> None:
        for iteration in iterations:
            for split in range(128):
                for directory in (self.get_split_results_dir, self.get_pickled_sims_dir,
                                  self.get_tarred_sim_dir):
                    os.makedirs(directory(root, iteration, split, follow), exist_ok=True)

    def get_root_dir(self, root: int) -> str:
        if root == 0:
            return self.root_0
        else:
            return self.root_1

    # In network_simulations/
    def get_freqs_file(self, root: int) -> str:
        return self.get_root_dir(root) + "/aggregated_frequencies.txt"

    def get_its_dir(self, root: int) -> str:
        return self.get_root_dir(root) + self.its_dir

    def get_follow_dir(self, root: int) -> str:
        return self.get_root_dir(root) + self.follow_dir

    # In Iterations/
    def get_its_num_dir(self, root: int, it: int | str, follow: bool = False) -> str:
        if follow:
            return self.get_follow_dir(root) + self.its_prefix + str(it)
        else:
            return self.get_its_dir(root) + self.its_prefix + str(it)

    # In Iteration_n/
    def get_splits_dir(self, root: int, it: int | str, follow: bool = False) -> str:
        return self.get_its_num_dir(root, it, follow) + self.splits_dir

    def get_splits_num_dir(
        self, root: int, it: int | str, split: int | str, follow: bool = False
    ) -> str:
        return self.get_splits_dir(root, it, follow) \
               + self.splits_prefix + str(split)

    # In splits/
    def get_split_results_dir(
        self, root: int, it: int | str, split: int | str, follow: bool = False
    ) -> str:
        return self.get_splits_num_dir(root, it, split, follow) + \
               self.results_dir

    def get_pickled_sims_dir(
        self, root: int, it: int | str, split: int | str, follow: bool = False
    ) -> str:
        return self.get_splits_num_dir(root, it, split, follow) \
               + self.pickled_dicts_dir

    def get_tarred_sim_dir(
        self, root: int, it: int | str, split: int | str, follow: bool = False
    ) -> str:
        return self.get_splits_num_dir(root, it, split, follow) \
               + self.tarred_simulations_dir
