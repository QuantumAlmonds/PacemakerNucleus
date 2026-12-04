"""Publish complete split files and associate every result with its source batch."""
from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from Iteration import Iteration

import os
from pathlib import Path
import pickle
from tempfile import NamedTemporaryFile
from uuid import uuid4

import numpy as np


def write_pickle(path: str | Path, value: object) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            pickle.dump(value, stream, protocol=pickle.HIGHEST_PROTOCOL)
            stream.close()
            os.replace(temp, path)
        finally:
            if temp.exists():
                temp.unlink()


def split_iteration(
    iteration: Iteration,
    split_dirs: Sequence[str | Path],
    num_splits: int,
    max_num_sims: int | None = None,
) -> None:
    start = iteration.next_node_idx
    received = 0 if iteration.results is None else len(iteration.results)
    if start != received:
        raise ValueError("Resume from the checkpoint preceding the outstanding split")
    stop = len(iteration.nodes_scaled)
    if max_num_sims is not None:
        if max_num_sims < 0:
            raise ValueError("max_num_sims must be nonnegative")
        stop = min(stop, start + max_num_sims)
    if len(split_dirs) != num_splits or num_splits < 1:
        raise ValueError("Provide one directory per split")
    cycle = uuid4().hex
    chunks = np.array_split(iteration.nodes_scaled[start:stop], num_splits)
    for index, (directory, nodes) in enumerate(zip(split_dirs, chunks)):
        write_pickle(Path(directory) / cycle / f"split_{index}.pkl", nodes)
    iteration.split_cycle = cycle
    iteration.split_count = num_splits
    iteration.split_start = start
    iteration.next_node_idx = stop
    iteration.save()
    write_pickle(Path(split_dirs[0]).parent / "active_cycle.pkl", cycle)
    print(f"Split batch ID: {cycle}")


def collect_results(iteration: Iteration, directories: Sequence[str | Path]) -> None:
    if not getattr(iteration, "split_cycle", None):
        raise ValueError("Rerun Split_iteration.py from the pre-split checkpoint to identify this batch")
    if len(directories) != iteration.split_count:
        raise ValueError("Split count differs from the checkpoint")
    start = iteration.split_start
    received = 0 if iteration.results is None else len(iteration.results)
    if received != start:
        raise ValueError("This batch overlaps previous results or skips nodes")
    requested = iteration.nodes_scaled[start:iteration.next_node_idx]
    chunks = np.array_split(requested, iteration.split_count)
    arrays = []
    for index, (directory, expected) in enumerate(zip(directories, chunks)):
        path = Path(directory) / iteration.split_cycle / f"results_{index}.pkl"
        with path.open("rb") as stream:
            rows = pickle.load(stream)
        if rows.shape != (len(expected), expected.shape[1] + 1) or not np.array_equal(rows[:, :-1], expected):
            raise ValueError(f"Unexpected result coordinates in {path}")
        if not np.isfinite(rows[:, -1]).all():
            raise ValueError(f"Nonfinite frequency in {path}")
        arrays.append(rows)
    iteration.update_results(np.vstack(arrays))
