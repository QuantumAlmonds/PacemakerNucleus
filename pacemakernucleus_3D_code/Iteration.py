from split_batch import split_iteration, write_pickle
import numpy as np
import FileTree as ft
from datetime import datetime


class Iteration:
    """A grid checkpoint with sampled coordinates, cubes, and split progress."""

    isFollowing = False

    def __init__(self, func_name, sol_range, num_div, it_step, nodes_scaled,
                 nodes_discrete, cu, no, status=None, next_node_idx=0):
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
        self.results = None

    def save(self):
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

    def give_shapes(self):
        return (self.results, self.nodes_discrete, self.No, self.Cu,
                self.num_div, self.sol_range, self.it_step)

    def give_it_step(self):
        return self.it_step

    def give_file_name(self):
        return self.file_name

    def do_split(self, split_dirs, num_splits, max_num_sims=None):
        split_iteration(self, split_dirs, num_splits, max_num_sims)

    def update_results(self, np_arr):
        if self.results is None:
            self.results = np_arr
        else:
            self.results = np.vstack((self.results, np_arr))
