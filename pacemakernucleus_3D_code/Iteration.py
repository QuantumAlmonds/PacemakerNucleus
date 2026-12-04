from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from adaptive_grid import Bounds, Coordinates, Cubes, Values, Vertices

from split_batch import split_iteration, write_pickle
import numpy as np
import FileTree as ft
from datetime import datetime


class Iteration:
    """A grid checkpoint with sampled coordinates, cubes, and split progress."""

    split_cycle: str
    split_count: int
    split_start: int
    isFollowing = False

    def __init__(
        self,
        func_name: str,
        sol_range: Bounds,
        num_div: Sequence[int],
        it_step: int,
        nodes_scaled: Coordinates,
        nodes_discrete: Vertices,
        cu: Cubes,
        no: Values,
        status: str | None = None,
        next_node_idx: int = 0,
    ) -> None:
        self.func_name = func_name
        self.sol_range = sol_range
        self.num_div = num_div
        self.it_step = it_step
        self.nodes_scaled = nodes_scaled
        self.nodes_discrete = nodes_discrete
        self.Cu = cu
        self.No = no
        self.file_tree = ft.FileTree()
        self.status = status
        self.file_name = f"{status}_sim_iteration_{it_step}"
        self.next_node_idx = next_node_idx
        self.results: Coordinates | None = None

    def save(self) -> None:
        if self.results is None:
            self.status = "_pre"
        elif len(self.results) < len(self.nodes_scaled):
            self.status = "_inter"
        else:
            self.status = "_post"

        file_name = f"{datetime.now()}{self.status}_sim_iteration_{self.it_step}"
        directory = self.file_tree.get_its_num_dir(0, self.it_step, self.isFollowing)
        write_pickle(f"{directory}/{file_name}.pkl", self)
        print(f"Iteration saved as {file_name}")

    def give_shapes(
        self,
    ) -> tuple[Coordinates | None, Vertices, Values, Cubes, Sequence[int], Bounds, int]:
        return (self.results, self.nodes_discrete, self.No, self.Cu,
                self.num_div, self.sol_range, self.it_step)

    def give_it_step(self) -> int:
        return self.it_step

    def give_file_name(self) -> str:
        return self.file_name

    def do_split(
        self, split_dirs: Sequence[str | Path], num_splits: int, max_num_sims: int | None = None
    ) -> None:
        split_iteration(self, split_dirs, num_splits, max_num_sims)

    def update_results(self, np_arr: Coordinates) -> None:
        if self.results is None:
            self.results = np_arr
        else:
            self.results = np.vstack((self.results, np_arr))
