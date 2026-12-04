"""Advance surface following from a completed checkpoint."""
from __future__ import annotations

import sys

from adaptive_grid import new_follow_step, ordered_measurements
from typing import cast
from checkpoint_io import load_checkpoint
from FileTree import FileTree
from Iteration_Follow import Iteration


def gen_new_it(pre: str, it: int, isFollowing: bool = True) -> None:
    checkpoint = cast(Iteration, load_checkpoint(FileTree().get_its_num_dir(0, it), pre))
    if checkpoint.results is None:
        raise ValueError("Surface following requires a checkpoint with measurements")
    rows = ordered_measurements(checkpoint.nodes_scaled, checkpoint.results)
    checkpoint.No.update(zip(checkpoint.nodes_discrete, rows[:, -1]))

    scaled, nodes, pending, boundary = new_follow_step(
        checkpoint.No, checkpoint.Cu_add, checkpoint.Cu,
        checkpoint.sol_range, checkpoint.num_div, checkpoint.it_step
    )
    following = Iteration(checkpoint.func_name, checkpoint.sol_range, checkpoint.num_div,
                          checkpoint.it_step, scaled, nodes, boundary, pending, checkpoint.No)
    following.save()
    print(f"{len(nodes)} nodes in the next follow step")


if __name__ == "__main__":
    gen_new_it(sys.argv[1], int(sys.argv[2]))
