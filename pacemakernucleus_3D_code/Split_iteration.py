from __future__ import annotations

import sys
from checkpoint_io import load_checkpoint
import FileTree as ft


def split(t: str, iteration: int, max_sims: int | None, splits: int) -> None:
    tree = ft.FileTree()
    directory = tree.get_its_num_dir(0, iteration)
    checkpoint = load_checkpoint(directory, t, suffix=f"_sim_iteration_{iteration}.pkl",
                                 statuses=("_pre_", "_inter_"))
    split_dirs = [tree.get_splits_num_dir(0, iteration, i) for i in range(splits)]
    checkpoint.file_tree = tree
    checkpoint.do_split(split_dirs, splits, max_sims)
    print("It split completed successfully.")


if __name__ == '__main__':
    # Split setup
    time = sys.argv[1]
    iteration = int(sys.argv[2])
    n_splits = int(sys.argv[3])
    max_sims = None
    split(time, iteration, max_sims, n_splits)
