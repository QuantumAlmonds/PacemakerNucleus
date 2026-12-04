"""Initialize surface following from two successive refinement checkpoints."""
from __future__ import annotations

import sys

from adaptive_grid import initialize_follow
from checkpoint_io import load_checkpoint
from FileTree import FileTree
from Iteration_Follow import Iteration


def main(previous_selector: str, refined_selector: str, iteration: int = 5) -> None:
    tree = FileTree()
    previous = load_checkpoint(tree.get_its_num_dir(0, iteration), previous_selector)
    refined = load_checkpoint(tree.get_its_num_dir(0, iteration + 1), refined_selector)
    scaled, nodes, pending, boundary = initialize_follow(
        refined.No, previous.Cu, previous.sol_range, previous.num_div, previous.it_step
    )
    checkpoint = Iteration("network_simulations_3D", previous.sol_range, previous.num_div,
                           previous.it_step, scaled, nodes, boundary, pending, refined.No)
    checkpoint.save()
    print(f"{len(scaled)} nodes to simulate in this follow step")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 5)
