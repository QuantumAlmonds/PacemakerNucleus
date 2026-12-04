import sys
import FileTree as ft
from split_batch import collect_results
from checkpoint_io import load_checkpoint

if __name__ == "__main__":
    it_file_time = str(sys.argv[1])
    iteration = int(sys.argv[2])
    n_splits = int(sys.argv[3])
    tree = ft.FileTree()
    it_dir = tree.get_its_num_dir(0, iteration)
    results_dir_list = [f"{tree.get_split_results_dir(0, iteration, j)}" for j in range(n_splits)]
    It = load_checkpoint(it_dir, it_file_time)
    collect_results(It, results_dir_list)
    It.file_tree = tree
    It.save()
