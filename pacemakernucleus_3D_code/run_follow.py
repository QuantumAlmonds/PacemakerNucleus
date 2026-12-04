import faulthandler
import pickle as pkl
import time
import sys
from typing import cast
from checkpoint_io import load_checkpoint

import numpy as np
from neuron import h
from adaptive_grid import new_follow_step
from Iteration_Follow import Iteration
import FileTree as ft
from network import network_func
from split_batch import write_pickle
from pathlib import Path


if __name__ == "__main__":
    h.nrnmpi_init()
    pc = h.ParallelContext()
    faulthandler.enable()
    h.load_file("nrngui.hoc")
    iteration = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    selector = sys.argv[2] if len(sys.argv) > 2 else "next_step.pkl"
    Iteration_path = ft.FileTree().get_its_num_dir(0, iteration)
    Old_Iteration = cast(Iteration, load_checkpoint(Iteration_path, selector))

    SIM_NAME = "network_simulations_3D"

    t_start = time.perf_counter()
    pc.runworker()
    results, nodes_discrete, No, Cu_br, num_div, sol_range, it_step = \
        Old_Iteration.give_shapes()
    Cu_add = Old_Iteration.give_cu_add()
    nodes_scaled = Old_Iteration.nodes_scaled

    while len(nodes_scaled):
        n_nodes_new = nodes_scaled.shape[0]
        freqs = np.zeros(n_nodes_new)

        for z, node in enumerate(nodes_scaled):
            pc.submit(network_func, (node, z))
        while pc.working():
            frequency, idx = pc.pyret()
            freqs[idx] = frequency

        # adding new results to node dictionary
        for i in range(n_nodes_new):
            No[nodes_discrete[i]] = freqs[i]
        nodes_scaled, nodes_discrete, Cu_add, Cu_br = new_follow_step(No,
                                                                      Cu_add,
                                                                      Cu_br,
                                                                      sol_range,
                                                                      num_div,
                                                                      it_step)
        next_step = Iteration(SIM_NAME, sol_range, num_div, it_step,
                                  nodes_scaled, nodes_discrete, Cu_br,
                                  Cu_add, No)
        print(f"{len(nodes_scaled)} new nodes to sim in next follow step.")
        write_pickle(Path(Iteration_path) / "next_step.pkl", next_step)

    finalized_surface = Iteration(SIM_NAME, sol_range, num_div, it_step,
                                  nodes_scaled, nodes_discrete, Cu_br,
                                  Cu_add, No)
    with open(f"{Iteration_path}/finalized_surface.pkl", "wb") as f:
        pkl.dump(finalized_surface, f)
        print("file dumped")

    t_end = time.perf_counter()
    print('Solution surface following has been completed.\n'
          'Overall time consumption:', str(t_end - t_start), '[second]\n'
                                                             'Overall number '
                                                             'of nodes:',
          str(len(No)))

    pc.done()
    h.quit()
