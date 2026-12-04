"""Surface-following checkpoint. Keep the class path for existing pickle files."""
from Iteration import Iteration as GridIteration


class Iteration(GridIteration):
    """Extend a grid checkpoint with the pending surface cubes."""

    def __init__(self, func_name, sol_range, num_div, it_step, nodes_scaled,
                 nodes_discrete, cu, cu_add, no, status=None, next_node_idx=0,
                 isFollowing=False):
        super().__init__(func_name, sol_range, num_div, it_step, nodes_scaled,
                         nodes_discrete, cu, no, status, next_node_idx)
        self.Cu_add = cu_add
        self.isFollowing = isFollowing

    def give_cu_add(self):
        return self.Cu_add
