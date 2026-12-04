"""Locate and read a trusted checkpoint selected by filename or timestamp."""
from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from Iteration import Iteration

from pathlib import Path
import pickle


def load_checkpoint(
    directory: str | Path, selector: str, *, suffix: str = ".pkl", statuses: Sequence[str] = ()
) -> Iteration:
    candidates = sorted(
        path for path in Path(directory).iterdir()
        if path.is_file() and path.name.endswith(suffix)
        and selector in path.name
        and (not statuses or any(status in path.name for status in statuses))
    )
    exact = Path(directory) / selector
    if exact in candidates:
        candidates = [exact]
    if len(candidates) != 1:
        raise ValueError(
            f"Expected one checkpoint matching {selector!r} in {directory}, "
            f"found {len(candidates)}"
        )
    with candidates[0].open("rb") as stream:
        return pickle.load(stream)
