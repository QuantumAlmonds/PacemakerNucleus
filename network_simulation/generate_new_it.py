"""Refine the grid from a completed iteration checkpoint."""
from __future__ import annotations

import sys

from adaptive_grid import new_iteration
from checkpoint_io import load_checkpoint
from FileTree import FileTree
from Iteration import Iteration


def gen_new_it(pre: str, it: int) -> None:
    checkpoint = load_checkpoint(FileTree().get_its_num_dir(0, it), pre)
    results, vertices, prior_values, cells, divisions, bounds, level = checkpoint.give_shapes()
    if results is None:
        raise ValueError("Refinement requires a checkpoint with measurements")
    scaled, nodes, values, cubes = new_iteration(results, vertices, prior_values, cells,
                                                divisions, bounds, level)
    refined = Iteration("network_simulations_3D", checkpoint.sol_range, checkpoint.num_div,
                        checkpoint.it_step + 1, scaled, nodes, cubes, values)
    refined.save()


if __name__ == "__main__":
    gen_new_it(sys.argv[1], int(sys.argv[2]))
