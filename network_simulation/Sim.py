from __future__ import annotations

from numpy.typing import NDArray
import numpy as np
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PN_Modeling import PacemakerCell, RelayCell



class Sim(object):
    """
    Represents a neuron simulation that has already been run.
        :param node_arr = (np.Array) gives parameters passed to simulation
        :param frequency = (real) the frequency of spontaneous oscillations
        :param all_cells = (List of PacemakerCell and RelayCell) Contains all cell objects which can be used
            for data analysis of network activity
        :param run_time = (float) total time the simulation took to execute.
        :param results_index = (int) index of this node's position in the array for this split.
    """
    def __init__(
        self,
        node_arr: NDArray[np.float64],
        frequency: float,
        all_cells: list[PacemakerCell | RelayCell],
        run_time: float,
        results_index: int,
    ) -> None:
        self.node = node_arr
        self.freq = frequency
        self.all_cells = all_cells
        self.run_time = run_time
        self.results_index = results_index

    def give_node(self) -> NDArray[np.float64]:
        return self.node

    def give_freq(self) -> float:
        return self.freq

    def give_cells(self) -> list[PacemakerCell | RelayCell]:
        return self.all_cells

    def give_run_time(self) -> float:
        return self.run_time

    def give_results_idx(self) -> int:
        return self.results_index
