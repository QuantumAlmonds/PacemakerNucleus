"""Surface-following checkpoint. Keep the class path for existing pickle files."""
from __future__ import annotations

from collections.abc import Sequence
from adaptive_grid import Bounds, Coordinates, Cubes, Values, Vertices

from Iteration import Iteration as GridIteration


class Iteration(GridIteration):
    """Extend a grid checkpoint with the pending surface cubes."""

    def __init__(
        self,
        func_name: str,
        sol_range: Bounds,
        num_div: Sequence[int],
        it_step: int,
        nodes_scaled: Coordinates,
        nodes_discrete: Vertices,
        cu: Cubes,
        cu_add: Cubes,
        no: Values,
        status: str | None = None,
        next_node_idx: int = 0,
        isFollowing: bool = False,
    ) -> None:
        super().__init__(func_name, sol_range, num_div, it_step, nodes_scaled,
                         nodes_discrete, cu, no, status, next_node_idx)
        self.Cu_add = cu_add
        self.isFollowing = isFollowing

    def give_cu_add(self) -> Cubes:
        return self.Cu_add
