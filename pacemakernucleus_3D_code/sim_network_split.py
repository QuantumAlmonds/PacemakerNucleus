import sys
import faulthandler
from pathlib import Path
from neuron import h
import numpy as np
import pickle as pkl
import FileTree as ft
from network import network_func
from split_batch import write_pickle


if __name__ == '__main__':
    h.nrnmpi_init()
    pc = h.ParallelContext()
    faulthandler.enable()
    h.load_file("nrngui.hoc")
    split_identity = sys.argv[1]
    iteration_identity = sys.argv[2]
    job_id = sys.argv[3]
    file_tree = ft.FileTree()

    if int(split_identity) < 128:
        root_identity = 0
    else:
        root_identity = 1
    split_dir = file_tree.get_splits_num_dir(root_identity, iteration_identity,
                                             split_identity)
    results_dir = file_tree.get_split_results_dir(root_identity,
                                                  iteration_identity,
                                                  split_identity)
    pc.runworker()
    print(f"Job = {job_id}")
    print(f"Split = {split_identity}")
    # Simulation Variables
    if len(sys.argv) > 4 and sys.argv[4]:
        cycle = sys.argv[4]
    else:
        with (Path(split_dir).parent / "active_cycle.pkl").open("rb") as stream:
            cycle = pkl.load(stream)
    node_file = Path(split_dir) / cycle / f"split_{split_identity}.pkl"
    with node_file.open("rb") as stream:
        nodes = pkl.load(stream)
    print(f"Loaded {nodes.shape[0]} nodes")
    freqs = np.zeros(nodes.shape[0])
    for z, node in enumerate(nodes):
        pc.submit(network_func, (node, z))

    while pc.working():
        frequency, idx = pc.pyret()
        freqs[idx] = frequency
    results = np.c_[nodes, freqs]
    write_pickle(Path(results_dir) / cycle / f"results_{split_identity}.pkl", results)

    pc.done()
    h.quit()
